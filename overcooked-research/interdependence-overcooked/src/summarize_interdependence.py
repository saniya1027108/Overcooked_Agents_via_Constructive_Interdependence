"""
summarize_interdependence.py
-----------------------------
Runs interdependence analysis over a directory of Collab-Overcooked experiment
logs and writes the results to a separate CSV file.

Expected log directory structure (mirrors Collab-Overcooked evaluation):
    <log_dir>/
        <model_name>/
            <order_name>/
                experiment_<timestamp>_<order>.json
                ...

Output CSV columns
------------------
  model, order, file, succeeded, total_score,
  constructive, non_constructive, looping, irrelevant,
  total_interdependencies, interdependence_density, accepted_dependency_rate
"""

import csv
import os
from typing import Any, Dict, Optional, Tuple

from collab_log_parser import CollabEpisode
from collab_log_to_symbolic import build_symbolic_trace
from detect_interdependence import detect_interdependencies, ACCEPTED_DEPENDENCY_WINDOW

# CSV column order
_FIELDNAMES = [
    "model",
    "order",
    "level",           # NEW
    "accepted_window", # NEW
    "file",
    "succeeded",
    "total_score",
    "constructive",
    "non_constructive",
    "looping",
    "irrelevant",
    "total_interdependencies",
    "total_triggered_placements",
    "interdependence_density",
    "accepted_dependency_rate",
]

LEVEL_CONFIG: Dict[str, Dict[str, Any]] = {
    "level_1": {
        "tasks": [
            "baked_bell_pepper", "baked_sweet_potato",
            "boiled_egg", "boiled_mushroom", "boiled_sweet_potato",
        ],
        "window": 10,
    },
    "level_2": {
        "tasks": [
            "baked_potato_slices", "baked_pumpkin_slices",
            "boiled_corn_slices", "boiled_green_bean_slices",
            "boiled_potato_slices",
        ],
        "window": 20,
    },
    "level_3": {
        "tasks": [
            "baked_bell_pepper_soup", "baked_carrot_soup",
            "baked_mushroom_soup", "baked_potato_soup", "baked_pumpkin_soup",
        ],
        "window": 30,
    },
}


def _resolve_level(order: str) -> Tuple[str, int]:
    """Return (level_name, accepted_window) for a given order name."""
    for level_name, cfg in LEVEL_CONFIG.items():
        if order in cfg["tasks"]:
            return level_name, cfg["window"]
    # Fallback: order not in any known level config
    print(
        f"[WARN] order '{order}' not found in LEVEL_CONFIG — "
        f"using fallback window={ACCEPTED_DEPENDENCY_WINDOW}. "
        "Add this order to LEVEL_CONFIG if it is a known task."
    )
    return "unknown", ACCEPTED_DEPENDENCY_WINDOW


def analyze_log_file(path: str, accepted_window: int = ACCEPTED_DEPENDENCY_WINDOW) -> Optional[dict]:
    """
    Analyze a single experiment JSON log file.

    Returns a result dict suitable for a CSV row, or None if the file
    cannot be parsed.
    """
    try:
        episode = CollabEpisode.from_json(path)
        events, delivered = build_symbolic_trace(episode)
        result = detect_interdependencies(events, delivered, accepted_window=accepted_window)

        return {
            "file":                       os.path.basename(path),
            "succeeded":                  episode.succeeded,
            "total_score":                episode.total_score,
            "constructive":               result.constructive,
            "non_constructive":           result.non_constructive,
            "looping":                    result.looping,
            "irrelevant":                 result.irrelevant,
            "total_interdependencies":    result.total,
            "total_triggered_placements": result.total_triggered_placements,
            "interdependence_density":    round(result.interdependence_density, 4),
            "accepted_dependency_rate":   round(result.accepted_dependency_rate, 4),
        }
    except Exception as e:
        print(f"  [WARN] Could not process {path}: {e}")
        return None


def analyze_directory(log_dir: str, output_csv: str, level_filter: Optional[str] = None) -> None:
    """
    Walk *log_dir* for experiment_*.json files, run interdependence analysis,
    and write a result row for each episode to *output_csv*.

    Directory structure assumed:
        log_dir/<model>/<order>/experiment_*.json

    If the structure is flat (no model/order subdirs), model and order are
    set to "unknown".
    """
    rows = []

    for root, _, files in os.walk(log_dir):
        for fname in sorted(files):
            if not (fname.startswith("experiment") and fname.endswith(".json")):
                continue

            path = os.path.join(root, fname)

            # Infer model / order from relative path
            rel   = os.path.relpath(root, log_dir)
            parts = [p for p in rel.split(os.sep) if p and p != "."]
            if len(parts) >= 2:
                model = parts[0]
                order = parts[1]
            elif len(parts) == 1:
                model = "unknown"
                order = parts[0]
            else:
                model = "unknown"
                order = "unknown"

            level_name, window = _resolve_level(order)
            if level_filter and level_name != level_filter:
                continue  # skip tasks not in the requested level
            print(f"  Analyzing  model={model}  order={order}  file={fname}")
            row = analyze_log_file(path, accepted_window=window)
            if row:
                row["model"] = model
                row["order"] = order
                row["level"] = level_name
                row["accepted_window"] = window
                rows.append(row)

    if not rows:
        print("No experiment logs found — nothing written.")
        return

    os.makedirs(os.path.dirname(os.path.abspath(output_csv)), exist_ok=True)
    with open(output_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    print(
        f"\nDone.  {len(rows)} episode(s) analyzed.\n"
        f"Results → {output_csv}\n"
        f"(accepted_dependency_window = per-level config; L1=10, L2=20, L3=30)"
    )
