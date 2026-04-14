# Level 2 Interdependence Analysis — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Extend the interdependence analyzer to support Level 2 (slicing) tasks with a per-level `accepted_window` of 20 timesteps, emit `level` and `accepted_window` columns in all CSVs, and merge L1+L2 into a single results file.

**Architecture:** Add a `LEVEL_CONFIG` table to `summarize_interdependence.py` that maps each task name to its level and window. `analyze_directory()` resolves the window per-task automatically and passes it to `detect_interdependencies()`. No changes needed to the symbolic mapper (cutting-board lineage already works). Option C (pipeline stage annotation) is explicitly **deferred** and handled in a follow-up task after smoke tests pass.

**Tech Stack:** Python 3.8, pytest, csv stdlib, existing `detect_interdependencies(events, delivered, accepted_window=N)` API.

---

## Task 1: Add LEVEL_CONFIG and per-task window resolution to summarize_interdependence.py

**Files:**
- Modify: `src/summarize_interdependence.py`

This task adds the config table and threads the correct window into every analysis call. No test yet — that comes in Task 2.

**Step 1: Open the file and locate the imports block**

File: `src/summarize_interdependence.py`, lines ~1–30.

**Step 2: Add LEVEL_CONFIG dict after the imports block**

Replace this section (after `_FIELDNAMES`):
```python
_FIELDNAMES = [
    "model",
    "order",
    "file",
    ...
]
```

Add `LEVEL_CONFIG` immediately after `_FIELDNAMES`:

```python
# ---------------------------------------------------------------------------
# Level configuration
# ---------------------------------------------------------------------------

LEVEL_CONFIG: dict = {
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
}

def _resolve_level(order: str) -> tuple[str, int]:
    """Return (level_name, accepted_window) for a given order name."""
    for level_name, cfg in LEVEL_CONFIG.items():
        if order in cfg["tasks"]:
            return level_name, cfg["window"]
    return "unknown", ACCEPTED_DEPENDENCY_WINDOW   # fallback to module default
```

**Step 3: Update _FIELDNAMES to include new columns**

```python
_FIELDNAMES = [
    "model",
    "order",
    "level",                    # NEW
    "accepted_window",          # NEW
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
```

**Step 4: Update analyze_log_file() signature to accept window**

Change signature from:
```python
def analyze_log_file(path: str) -> Optional[dict]:
```
to:
```python
def analyze_log_file(path: str, accepted_window: int = ACCEPTED_DEPENDENCY_WINDOW) -> Optional[dict]:
```

And pass it through to `detect_interdependencies()`:
```python
result = detect_interdependencies(events, delivered, accepted_window=accepted_window)
```

**Step 5: Update analyze_directory() to resolve level+window per order and pass to analyze_log_file()**

In `analyze_directory()`, after inferring `model` and `order`, add:
```python
level_name, window = _resolve_level(order)
```

Then change the `analyze_log_file` call to:
```python
row = analyze_log_file(path, accepted_window=window)
```

And add the new columns to the row:
```python
if row:
    row["model"] = model
    row["order"] = order
    row["level"] = level_name          # NEW
    row["accepted_window"] = window    # NEW
    rows.append(row)
```

**Step 6: Update the Done message at the bottom of analyze_directory() to not hardcode the global window**

Replace:
```python
f"(accepted_dependency_window = {ACCEPTED_DEPENDENCY_WINDOW} timesteps)"
```
With:
```python
f"(accepted_dependency_window = per-level config; L1=10, L2=20)"
```

---

## Task 2: Write and run failing tests for LEVEL_CONFIG

**Files:**
- Create: `tests/test_level_config.py`
- Run with: `cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked && python -m pytest tests/test_level_config.py -v`

**Step 1: Create the test file**

```python
"""tests/test_level_config.py — Unit tests for LEVEL_CONFIG resolution."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from summarize_interdependence import LEVEL_CONFIG, _resolve_level, ACCEPTED_DEPENDENCY_WINDOW


def test_level_1_tasks_have_window_10():
    for task in LEVEL_CONFIG["level_1"]["tasks"]:
        level, window = _resolve_level(task)
        assert level == "level_1", f"{task} should be level_1"
        assert window == 10, f"{task} window should be 10"


def test_level_2_tasks_have_window_20():
    for task in LEVEL_CONFIG["level_2"]["tasks"]:
        level, window = _resolve_level(task)
        assert level == "level_2", f"{task} should be level_2"
        assert window == 20, f"{task} window should be 20"


def test_unknown_order_falls_back_to_default():
    level, window = _resolve_level("nonexistent_order")
    assert level == "unknown"
    assert window == ACCEPTED_DEPENDENCY_WINDOW


def test_level_1_has_5_tasks():
    assert len(LEVEL_CONFIG["level_1"]["tasks"]) == 5


def test_level_2_has_5_tasks():
    assert len(LEVEL_CONFIG["level_2"]["tasks"]) == 5


def test_no_task_appears_in_two_levels():
    seen = set()
    for cfg in LEVEL_CONFIG.values():
        for task in cfg["tasks"]:
            assert task not in seen, f"{task} appears in multiple levels"
            seen.add(task)
```

**Step 2: Run — expect FAIL (function not yet implemented)**

```bash
cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked
python -m pytest tests/test_level_config.py -v
```
Expected: `ImportError` or `AttributeError` on `_resolve_level`.

**Step 3: Implement Task 1 (the LEVEL_CONFIG code above)**

**Step 4: Run again — expect all PASS**

```bash
python -m pytest tests/test_level_config.py -v
```
Expected: 6 tests pass.

**Step 5: Commit**

```bash
cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked
git add src/summarize_interdependence.py tests/test_level_config.py
git commit -m "feat: add LEVEL_CONFIG with per-level accepted_window (L1=10, L2=20)"
```

---

## Task 3: Generate Level 2 synthetic test logs

**Files:**
- Modify: `tests/generate_test_log.py`

Level 2 pipeline (e.g. `boiled_corn_slices`):
```
Agent 0: pickup(corn, ingredient_dispenser)
Agent 0: put_obj_in_utensil(cutting_board0)
Agent 0: cut(cutting_board0)
Agent 0: pickup(corn_slices, cutting_board0)
Agent 0: place_obj_on_counter()              ← trigger (effect)
Agent 1: pickup(corn_slices, counter)        ← acceptance (within window)
Agent 1: put_obj_in_utensil(pot0)
Agent 1: cook(pot0)
Agent 1: pickup(boiled_corn_slices, pot0)
Agent 1: fill_dish_with_food(pot0)
Agent 1: deliver_soup()
```

Three Level 2 scenarios to add (mirrors L1 scenario structure):
- `scenario_A_level2`: post-cut counter handoff → 1 constructive interdependency
- `scenario_B_level2`: Agent 0 does full pipeline alone (no handoff) → 0 interdependencies
- `scenario_C_level2`: handoff but pickup >20 timesteps later → 0 interdependencies

**Step 1: Add a `make_level2_scenarios()` function to generate_test_log.py**

Add after the existing `make_scenario_*` functions:

```python
def make_level2_scenario_A(order: str = "boiled_corn_slices") -> dict:
    """
    Level 2 Scenario A: post-cut counter handoff.
    Agent 0 slices, places slices on counter.
    Agent 1 picks up slices (within window=20), cooks, delivers.
    Expected: 1 constructive interdependency.
    """
    # Use the same _make_log() helper as L1 scenarios, but with a cutting step.
    # Action sequences (agent_0, agent_1) at each timestamp:
    steps = [
        # t=1  Agent 0 fetches ingredient, Agent 1 fetches dish
        ("pickup(corn,ingredient_dispenser)", "pickup(dish,dish_dispenser)"),
        # t=2  Agent 0 puts on cutting board
        ("put_obj_in_utensil(cutting_board0)", "[NONE]"),
        # t=3  Agent 0 cuts
        ("cut(cutting_board0)", "[NONE]"),
        # t=4  Agent 0 picks up slices
        ("pickup(corn_slices,cutting_board0)", "[NONE]"),
        # t=5  Agent 0 places slices on counter  ← TRIGGER
        ("place_obj_on_counter()", "[NONE]"),
        # t=6  Agent 1 picks up slices from counter  ← ACCEPTANCE (window=20, Δt=1)
        ("[NONE]", "pickup(corn_slices,counter)"),
        # t=7  Agent 1 puts in pot
        ("[NONE]", "put_obj_in_utensil(pot0)"),
        # t=8  Agent 1 cooks
        ("[NONE]", "cook(pot0)"),
        # t=9  Agent 1 picks up cooked slices
        ("[NONE]", "pickup(boiled_corn_slices,pot0)"),
        # t=10 Agent 1 fills dish
        ("[NONE]", "fill_dish_with_food(pot0)"),
        # t=11 Agent 1 delivers
        ("[NONE]", "deliver_soup()"),
    ]
    return _make_log(order=order, steps=steps, score=20)


def make_level2_scenario_B(order: str = "boiled_corn_slices") -> dict:
    """
    Level 2 Scenario B: Agent 0 does the full pipeline alone, no counter handoff.
    Expected: 0 interdependencies.
    """
    steps = [
        ("pickup(corn,ingredient_dispenser)", "[NONE]"),
        ("put_obj_in_utensil(cutting_board0)", "[NONE]"),
        ("cut(cutting_board0)", "[NONE]"),
        ("pickup(corn_slices,cutting_board0)", "[NONE]"),
        ("put_obj_in_utensil(pot0)", "[NONE]"),
        ("cook(pot0)", "[NONE]"),
        ("pickup(dish,dish_dispenser)", "[NONE]"),
        ("fill_dish_with_food(pot0)", "[NONE]"),
        ("deliver_soup()", "[NONE]"),
    ]
    return _make_log(order=order, steps=steps, score=20)


def make_level2_scenario_C(order: str = "boiled_corn_slices") -> dict:
    """
    Level 2 Scenario C: counter handoff BUT pickup is >20 timesteps after placement.
    Expected: 0 interdependencies (window exceeded).
    """
    steps = [
        ("pickup(corn,ingredient_dispenser)", "[NONE]"),
        ("put_obj_in_utensil(cutting_board0)", "[NONE]"),
        ("cut(cutting_board0)", "[NONE]"),
        ("pickup(corn_slices,cutting_board0)", "[NONE]"),
        ("place_obj_on_counter()", "[NONE]"),   # t=5: TRIGGER
    ]
    # pad 21 no-op steps to exceed window=20
    for _ in range(21):
        steps.append(("[NONE]", "[NONE]"))
    # t=27: ACCEPTANCE — but Δt=22 > window=20
    steps.append(("[NONE]", "pickup(corn_slices,counter)"))
    steps.append(("[NONE]", "put_obj_in_utensil(pot0)"))
    steps.append(("[NONE]", "cook(pot0)"))
    steps.append(("[NONE]", "pickup(boiled_corn_slices,pot0)"))
    steps.append(("[NONE]", "fill_dish_with_food(pot0)"))
    steps.append(("[NONE]", "deliver_soup()"))
    return _make_log(order=order, steps=steps, score=20)
```

**Step 2: Add Level 2 generation to `main()` of generate_test_log.py**

In the `if __name__ == "__main__":` block, add:

```python
# Level 2 scenarios
for scenario_fn, suffix in [
    (make_level2_scenario_A, "scenario_A_level2"),
    (make_level2_scenario_B, "scenario_B_level2"),
    (make_level2_scenario_C, "scenario_C_level2"),
]:
    log = scenario_fn()
    order = log["order"]
    out_dir = os.path.join(TEST_DATA_DIR, order)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"experiment_test_{suffix}.json")
    with open(out_path, "w") as f:
        json.dump(log, f, indent=2)
    print(f"  Written: {out_path}")
```

**Step 3: Run generator**

```bash
cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked
python tests/generate_test_log.py
```
Expected: 3 new files in `test_data/boiled_corn_slices/`.

---

## Task 4: Write and run Level 2 smoke tests

**Files:**
- Create: `tests/test_level2_smoke.py`

**Step 1: Create the test file**

```python
"""
tests/test_level2_smoke.py
--------------------------
Smoke tests for Level 2 (slicing) interdependence detection.

Scenario A: post-cut counter handoff → 1 constructive, density=1.0
Scenario B: no handoff              → 0 interdependencies
Scenario C: handoff outside window  → 0 interdependencies (window=20)
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from collab_log_parser import CollabEpisode
from collab_log_to_symbolic import build_symbolic_trace
from detect_interdependence import detect_interdependencies

TEST_DATA = os.path.join(os.path.dirname(__file__), "..", "test_data", "boiled_corn_slices")
WINDOW_L2 = 20   # Level 2 window


def _load(suffix: str):
    path = os.path.join(TEST_DATA, f"experiment_test_{suffix}.json")
    episode = CollabEpisode.from_json(path)
    events, delivered = build_symbolic_trace(episode)
    return detect_interdependencies(events, delivered, accepted_window=WINDOW_L2)


def test_scenario_A_one_constructive():
    result = _load("scenario_A_level2")
    assert result.constructive == 1, f"expected 1 constructive, got {result.constructive}"
    assert result.looping == 0
    assert result.irrelevant == 0
    assert result.interdependence_density == 1.0


def test_scenario_B_no_interdependency():
    result = _load("scenario_B_level2")
    assert result.total == 0, f"expected 0 total, got {result.total}"
    assert result.constructive == 0


def test_scenario_C_window_exceeded():
    result = _load("scenario_C_level2")
    assert result.total == 0, \
        f"pickup >20 steps after placement should not count; got total={result.total}"


def test_scenario_A_accepted_dependency_rate():
    result = _load("scenario_A_level2")
    # 1 placement triggered, 1 accepted → rate = 1.0
    assert result.accepted_dependency_rate == 1.0


def test_scenario_A_lineage_constructive():
    """
    Verify that ingredient_ids chain (corn → corn_slices → boiled_corn_slices)
    is correctly traced and the handoff is classified constructive, not irrelevant.
    """
    result = _load("scenario_A_level2")
    events_classified = [e for e in result.events if e.category == "constructive"]
    assert len(events_classified) == 1
    assert "corn" in events_classified[0].obj_type or "slices" in events_classified[0].obj_type
```

**Step 2: Run — expect FAIL (test data not generated yet)**

```bash
cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked
python -m pytest tests/test_level2_smoke.py -v
```
Expected: `FileNotFoundError` (test data not generated yet).

**Step 3: Generate test data (Task 3 must be complete)**

```bash
python tests/generate_test_log.py
```

**Step 4: Run again — expect all PASS**

```bash
python -m pytest tests/test_level2_smoke.py -v
```
Expected: 5 tests pass.

**Step 5: Run full test suite to verify L1 still passes**

```bash
python -m pytest tests/ -v
```
Expected: all existing + new tests pass.

**Step 6: Commit**

```bash
git add tests/generate_test_log.py tests/test_level2_smoke.py test_data/
git commit -m "test: add Level 2 synthetic scenarios and smoke tests (window=20)"
```

---

## Task 5: Run 30 Level 2 episodes (6 per task) and produce results

**Step 1: Run all 5 Level 2 tasks in parallel (background)**

```bash
cd /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src

python main.py --order baked_potato_slices   --gpt_model gpt-4o --episode 6 &
python main.py --order baked_pumpkin_slices  --gpt_model gpt-4o --episode 6 &
python main.py --order boiled_corn_slices    --gpt_model gpt-4o --episode 6 &
python main.py --order boiled_green_bean_slices --gpt_model gpt-4o --episode 6 &
python main.py --order boiled_potato_slices  --gpt_model gpt-4o --episode 6 &
wait
echo "All done"
```

**Step 2: Verify 30 log files were created**

```bash
ls /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src/data/gpt-4o/baked_potato_slices/   | wc -l
ls /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src/data/gpt-4o/baked_pumpkin_slices/  | wc -l
ls /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src/data/gpt-4o/boiled_corn_slices/    | wc -l
ls /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src/data/gpt-4o/boiled_green_bean_slices/ | wc -l
ls /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src/data/gpt-4o/boiled_potato_slices/  | wc -l
```
Expected: 6 files per task directory.

**Step 3: Run interdependence analysis on Level 2 logs only**

```bash
cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked

python run_analysis.py \
    --log_dir ../Collab-Overcooked/src/data/ \
    --output  results/level2_results.csv \
    --level   level_2
```

> Note: `--level` filter is added in Task 6. If not yet implemented, analyze the full directory and filter the CSV manually.

**Step 4: Verify `level` and `accepted_window` columns appear in CSV**

```bash
head -2 results/level2_results.csv
```
Expected: headers include `level,accepted_window`; first data row has `level_2,20`.

---

## Task 6: Add --level filter flag to run_analysis.py (optional but clean)

**Files:**
- Modify: `run_analysis.py`
- Modify: `src/summarize_interdependence.py`

**Step 1: Add `--level` argument to run_analysis.py**

```python
parser.add_argument(
    "--level",
    default=None,
    help="If set, only analyze tasks belonging to this level "
         "(e.g. level_1, level_2). Default: analyze all.",
)
```

**Step 2: Pass it to analyze_directory()**

```python
analyze_directory(args.log_dir, args.output, level_filter=args.level)
```

**Step 3: Add `level_filter` param to analyze_directory()**

```python
def analyze_directory(log_dir: str, output_csv: str, level_filter: str = None) -> None:
```

Inside the loop, after inferring `order`, add:

```python
level_name, window = _resolve_level(order)
if level_filter and level_name != level_filter:
    continue   # skip tasks not in the requested level
```

**Step 4: Test the filter**

```bash
# Should only produce level_2 rows
python run_analysis.py \
    --log_dir ../Collab-Overcooked/src/data/ \
    --output  results/level2_results.csv \
    --level   level_2

# Should only produce level_1 rows
python run_analysis.py \
    --log_dir ../Collab-Overcooked/src/data/ \
    --output  results/level1_results_v2.csv \
    --level   level_1
```

---

## Task 7: Merge L1 + L2 into all_levels_results.csv

**Step 1: Run analysis for all levels**

```bash
cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked

python run_analysis.py \
    --log_dir ../Collab-Overcooked/src/data/ \
    --output  results/all_levels_results.csv
```

**Step 2: Verify merged output**

```bash
python3 - << 'EOF'
import csv
from collections import Counter

rows = list(csv.DictReader(open("results/all_levels_results.csv")))
level_counts = Counter(r["level"] for r in rows)
print("Episodes per level:", dict(level_counts))
print("Total rows:", len(rows))
EOF
```
Expected:
```
Episodes per level: {'level_1': 30, 'level_2': 30}
Total rows: 60
```

**Step 3: Commit**

```bash
git add run_analysis.py src/summarize_interdependence.py results/
git commit -m "feat: add --level filter and all_levels_results.csv merge (L1+L2)"
```

---

## Task 8: Final verification — full test suite + smoke test

**Step 1: Run complete test suite**

```bash
cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked
python -m pytest tests/ -v
```
Expected: all tests pass including `test_level_config.py` and `test_level2_smoke.py`.

**Step 2: Run analysis smoke check on synthetic data**

```bash
python run_analysis.py \
    --log_dir test_data/ \
    --output  results/test_results_all.csv

python3 -c "
import csv
rows = list(csv.DictReader(open('results/test_results_all.csv')))
l2 = [r for r in rows if r['level'] == 'level_2']
print('L2 rows:', len(l2))
print('Windows:', set(r['accepted_window'] for r in l2))
a = next(r for r in l2 if 'scenario_A' in r['file'])
print('Scenario A constructive:', a['constructive'])
b = next(r for r in l2 if 'scenario_B' in r['file'])
print('Scenario B total:', b['total_interdependencies'])
c = next(r for r in l2 if 'scenario_C' in r['file'])
print('Scenario C total (should be 0):', c['total_interdependencies'])
"
```

Expected:
```
L2 rows: 3
Windows: {'20'}
Scenario A constructive: 1
Scenario B total: 0
Scenario C total (should be 0): 0
```

**Step 3: Commit final state**

```bash
git add .
git commit -m "feat: Level 2 interdependence analysis complete — 30 episodes, window=20, all tests pass"
```

---

## Option C Deferred: Pipeline Stage Annotation

> Do NOT implement until all Level 2 tasks above pass and the 30-episode results look clean.

When ready, the plan is:

1. Add `pipeline_stage: str` field to `InterdependenceEvent` in `detect_interdependence.py`
2. Infer stage from `placed_obj.obj_type` at trigger time:
   - type ends in `_slices` → `"post_cut"`
   - type is a raw ingredient (no `_slices`, `_cooked`, `_baked`) → `"pre_cut"`
   - type is a cooked result → `"pre_fill"`
3. Add `pipeline_stage` column to CSV
4. Write tests: `test_pipeline_stage.py`
5. Validate on Level 2 real episodes

---

## Success Criteria

| Check | Pass condition |
|-------|---------------|
| `test_level_config.py` | 6/6 pass |
| `test_level2_smoke.py` | 5/5 pass |
| Level 2 episodes | 30/30 succeeded |
| `level2_results.csv` | `level=level_2`, `accepted_window=20` in every row |
| `all_levels_results.csv` | 60 rows, 30 L1 + 30 L2 |
| Full test suite | all pass |
