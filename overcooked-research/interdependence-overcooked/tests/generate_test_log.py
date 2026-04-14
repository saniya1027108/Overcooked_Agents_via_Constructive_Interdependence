"""
generate_test_log.py
---------------------
Generates synthetic Collab-Overcooked experiment JSON logs for validating
the interdependence module without needing real API keys.

Each synthetic log is constructed from the known reference action sequences
for Level-1 tasks (Collab-Overcooked benchmark).  Three scenario types are
generated per order to exercise all code paths:

  scenario_A  – canonical counter-handoff (Agent 1 places → Agent 0 picks up)
                → should detect 1 constructive interdependency

  scenario_B  – Agent 0 fetches ingredient directly from dispenser (no handoff)
                → should detect 0 interdependencies

  scenario_C  – counter handoff BUT pickup happens 15 timesteps later
                (outside ACCEPTED_DEPENDENCY_WINDOW=10)
                → should detect 0 interdependencies (window exceeded)

Usage:
    python tests/generate_test_log.py

Output:
    test_data/<order>/  – one JSON file per scenario
"""

import json
import os
import sys
from datetime import datetime
from typing import Dict, List, Optional

# Allow running this file directly from the repo root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


# ---------------------------------------------------------------------------
# JSON schema helpers (mirrors Collab-Overcooked modules.py structure)
# ---------------------------------------------------------------------------

def _empty_agent_stats():
    return {
        "call": 0,
        "turn": [],
        "token": [],
    }


def _empty_error():
    return {
        "format_error": {"error_num": 0, "error_message": []},
        "validator_error": {"error_num": 0, "error_message": []},
    }


def _empty_correction():
    return {
        "format_correction": {"correction_num": 0, "correction_tokens": []},
        "validator_correction": {
            "correction_num": 0,
            "reflection_obtain": [],
            "correction_tokens": [],
        },
    }


def _make_timestep(ts: int, a0_action: str, a1_action: str,
                   order_list: List[str], score_at_ts: int = 0) -> dict:
    """Build one entry in the 'content' list."""
    return {
        "timestamp": ts,
        "order_list": order_list,
        "actions": [a0_action, a1_action],
        "map": "XXXPX\nI X1X\nC2X X\nD X O\nXBXSX",
        "statistical_data": {
            "score": score_at_ts,
            "communication": [_empty_agent_stats(), _empty_agent_stats()],
            "error": [_empty_error(), _empty_error()],
            "error_correction": [_empty_correction(), _empty_correction()],
        },
        "content": {
            "observation": [[], []],
            "reflection": [[], []],
            "content": [
                [{"agent": 0, "say": "[NOTHING]", "plan": a0_action}],
                [{"agent": 1, "say": "[NOTHING]", "plan": a1_action}],
            ],
            "action_list": [[a0_action], [a1_action]],
            "original_log": "",
        },
    }


def build_episode(
    order: str,
    agent0_actions: List[Dict],
    agent1_actions: List[Dict],
    score: int,
    order_finished: List[str],
    total_steps: int,
    order_list: List[str],
) -> dict:
    """
    Assemble a complete statistics_dict-compatible experiment JSON.
    """
    # Index actions by timestep for building the content array
    by_ts: Dict[int, List[Optional[str]]] = {}
    for a in agent0_actions:
        by_ts.setdefault(a["timestamp"], [None, None])[0] = a["action"]
    for a in agent1_actions:
        by_ts.setdefault(a["timestamp"], [None, None])[1] = a["action"]

    content = []
    for ts in range(total_steps):
        slot = by_ts.get(ts, [None, None])
        a0 = slot[0] or "[NONE]"
        a1 = slot[1] or "[NONE]"
        score_here = score if (ts == total_steps - 1 and score > 0) else 0
        content.append(_make_timestep(ts, a0, a1, order_list, score_here))

    return {
        "total_timestamp": list(range(total_steps)),
        "total_order_finished": order_finished,
        "total_score": score,
        "total_action_list": [agent0_actions, agent1_actions],
        "content": content,
    }


def save_episode(episode: dict, order: str, scenario: str, output_dir: str) -> str:
    """Save one episode JSON and return the file path."""
    dest = os.path.join(output_dir, order)
    os.makedirs(dest, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    fname = f"experiment_{ts}_{order}_{scenario}.json"
    path = os.path.join(dest, fname)
    with open(path, "w") as f:
        json.dump(episode, f, indent=2)
    return path


# ---------------------------------------------------------------------------
# Level-1 reference sequences (from Collab-Overcooked/src/prompts/reference/)
# ---------------------------------------------------------------------------

#  The canonical interdependence pattern for Level-1 tasks:
#    Agent 1: pickup(ingredient, ingredient_dispenser) → place_obj_on_counter()
#    Agent 0: pickup(ingredient, counter) → put_obj_in_utensil → cook/bake → pickup(result) → deliver

LEVEL1_TASKS = {
    "boiled_egg": {
        "ingredient": "egg",
        "utensil":    "pot0",
        "operation":  "cook",
        "result":     "boiled_egg",
    },
    "boiled_mushroom": {
        "ingredient": "mushroom",
        "utensil":    "pot0",
        "operation":  "cook",
        "result":     "boiled_mushroom",
    },
    "boiled_sweet_potato": {
        "ingredient": "sweet_potato",
        "utensil":    "pot0",
        "operation":  "cook",
        "result":     "boiled_sweet_potato",
    },
    "baked_bell_pepper": {
        "ingredient": "bell_pepper",
        "utensil":    "oven0",
        "operation":  "bake",
        "result":     "baked_bell_pepper",
    },
    "baked_sweet_potato": {
        "ingredient": "sweet_potato",
        "utensil":    "oven0",
        "operation":  "bake",
        "result":     "baked_sweet_potato",
    },
}


def _scenario_a(task: dict, order: str) -> dict:
    """
    Scenario A: canonical counter-handoff.
    Expected result: 1 constructive interdependency.

    Timeline:
      t=2  Agent 1 picks up ingredient from dispenser
      t=4  Agent 1 places on counter               ← trigger
      t=6  Agent 0 picks up from counter            ← accepted
      t=8  Agent 0 puts in utensil
      t=10 Agent 0 operates utensil
      t=14 Agent 0 picks up cooked result
      t=16 Agent 0 delivers
    """
    ing = task["ingredient"]
    uts = task["utensil"]
    op  = task["operation"]
    res = task["result"]

    a0 = [
        {"timestamp": 6,  "action": f"pickup({ing},counter)"},
        {"timestamp": 8,  "action": f"put_obj_in_utensil({uts})"},
        {"timestamp": 10, "action": f"{op}({uts})"},
        {"timestamp": 14, "action": f"pickup({res},{uts})"},
        {"timestamp": 16, "action": "deliver_soup()"},
    ]
    a1 = [
        {"timestamp": 2, "action": f"pickup({ing},ingredient_dispenser)"},
        {"timestamp": 4, "action": "place_obj_on_counter()"},
    ]
    return build_episode(
        order=order, agent0_actions=a0, agent1_actions=a1,
        score=20, order_finished=[order], total_steps=18,
        order_list=[order],
    )


def _scenario_b(task: dict, order: str) -> dict:
    """
    Scenario B: Agent 0 fetches directly from dispenser (no counter handoff).
    Expected result: 0 interdependencies.

    Timeline:
      t=2  Agent 0 picks up ingredient from dispenser (no Agent-1 involvement)
      t=4  Agent 0 puts in utensil
      t=6  Agent 0 operates utensil
      t=10 Agent 0 picks up result
      t=12 Agent 0 delivers
    """
    ing = task["ingredient"]
    uts = task["utensil"]
    op  = task["operation"]
    res = task["result"]

    a0 = [
        {"timestamp": 2,  "action": f"pickup({ing},ingredient_dispenser)"},
        {"timestamp": 4,  "action": f"put_obj_in_utensil({uts})"},
        {"timestamp": 6,  "action": f"{op}({uts})"},
        {"timestamp": 10, "action": f"pickup({res},{uts})"},
        {"timestamp": 12, "action": "deliver_soup()"},
    ]
    a1: list = []
    return build_episode(
        order=order, agent0_actions=a0, agent1_actions=a1,
        score=20, order_finished=[order], total_steps=14,
        order_list=[order],
    )


def _scenario_c(task: dict, order: str) -> dict:
    """
    Scenario C: counter handoff BUT pickup is 15 timesteps after placement
    (outside ACCEPTED_DEPENDENCY_WINDOW=10) → should detect 0 interdependencies.

    Timeline:
      t=2  Agent 1 picks up ingredient from dispenser
      t=4  Agent 1 places on counter               ← trigger
      t=19 Agent 0 picks up from counter            ← gap = 15 > window
      t=21 Agent 0 puts in utensil
      t=23 Agent 0 operates utensil
      t=27 Agent 0 picks up result
      t=29 Agent 0 delivers
    """
    ing = task["ingredient"]
    uts = task["utensil"]
    op  = task["operation"]
    res = task["result"]

    a0 = [
        {"timestamp": 19, "action": f"pickup({ing},counter)"},
        {"timestamp": 21, "action": f"put_obj_in_utensil({uts})"},
        {"timestamp": 23, "action": f"{op}({uts})"},
        {"timestamp": 27, "action": f"pickup({res},{uts})"},
        {"timestamp": 29, "action": "deliver_soup()"},
    ]
    a1 = [
        {"timestamp": 2, "action": f"pickup({ing},ingredient_dispenser)"},
        {"timestamp": 4, "action": "place_obj_on_counter()"},
    ]
    return build_episode(
        order=order, agent0_actions=a0, agent1_actions=a1,
        score=20, order_finished=[order], total_steps=31,
        order_list=[order],
    )


# ---------------------------------------------------------------------------
# Level-2 reference sequences (boiled_corn_slices: cut → cook → deliver)
# ---------------------------------------------------------------------------

def _scenario_a_level2(order: str = "boiled_corn_slices") -> dict:
    """
    Scenario A (Level 2): post-cut counter handoff → 1 constructive interdependency.

    Timeline:
      t=1  A0 picks up corn from dispenser;  A1 picks up dish from dish_dispenser
      t=2  A0 puts corn in cutting_board0
      t=3  A0 cuts cutting_board0
      t=4  A0 picks up corn_slices from cutting_board0
      t=5  A0 places corn_slices on counter              ← TRIGGER
      t=6  A1 picks up corn_slices from counter          ← ACCEPTANCE (Δt=1)
      t=7  A1 puts corn_slices in pot0
      t=8  A1 cooks pot0
      t=9  A1 picks up boiled_corn_slices from pot0
      t=10 A1 fills dish with food from pot0
      t=11 A1 delivers soup
    """
    a0 = [
        {"timestamp": 1,  "action": "pickup(corn,ingredient_dispenser)"},
        {"timestamp": 2,  "action": "put_obj_in_utensil(cutting_board0)"},
        {"timestamp": 3,  "action": "cut(cutting_board0)"},
        {"timestamp": 4,  "action": "pickup(corn_slices,cutting_board0)"},
        {"timestamp": 5,  "action": "place_obj_on_counter()"},
    ]
    a1 = [
        {"timestamp": 1,  "action": "pickup(dish,dish_dispenser)"},
        {"timestamp": 6,  "action": "pickup(corn_slices,counter)"},
        {"timestamp": 7,  "action": "put_obj_in_utensil(pot0)"},
        {"timestamp": 8,  "action": "cook(pot0)"},
        {"timestamp": 9,  "action": "pickup(boiled_corn_slices,pot0)"},
        {"timestamp": 10, "action": "fill_dish_with_food(pot0)"},
        {"timestamp": 11, "action": "deliver_soup()"},
    ]
    return build_episode(
        order=order, agent0_actions=a0, agent1_actions=a1,
        score=20, order_finished=[order], total_steps=13,
        order_list=[order],
    )


def _scenario_b_level2(order: str = "boiled_corn_slices") -> dict:
    """
    Scenario B (Level 2): Agent 0 does full pipeline alone, no counter handoff.
    Expected result: 0 interdependencies.

    Timeline:
      t=1  A0 picks up corn from dispenser
      t=2  A0 puts corn in cutting_board0
      t=3  A0 cuts cutting_board0
      t=4  A0 picks up corn_slices from cutting_board0
      t=5  A0 puts corn_slices in pot0
      t=6  A0 cooks pot0
      t=7  A0 picks up dish from dish_dispenser
      t=8  A0 fills dish with food from pot0
      t=9  A0 delivers soup
    """
    a0 = [
        {"timestamp": 1, "action": "pickup(corn,ingredient_dispenser)"},
        {"timestamp": 2, "action": "put_obj_in_utensil(cutting_board0)"},
        {"timestamp": 3, "action": "cut(cutting_board0)"},
        {"timestamp": 4, "action": "pickup(corn_slices,cutting_board0)"},
        {"timestamp": 5, "action": "put_obj_in_utensil(pot0)"},
        {"timestamp": 6, "action": "cook(pot0)"},
        {"timestamp": 7, "action": "pickup(dish,dish_dispenser)"},
        {"timestamp": 8, "action": "fill_dish_with_food(pot0)"},
        {"timestamp": 9, "action": "deliver_soup()"},
    ]
    a1: list = []
    return build_episode(
        order=order, agent0_actions=a0, agent1_actions=a1,
        score=20, order_finished=[order], total_steps=11,
        order_list=[order],
    )


def _scenario_c_level2(order: str = "boiled_corn_slices") -> dict:
    """
    Scenario C (Level 2): counter handoff BUT pickup is 22 timesteps later
    (outside ACCEPTED_DEPENDENCY_WINDOW=20) → should detect 0 interdependencies.

    Timeline:
      t=1  A0 picks up corn from dispenser
      t=2  A0 puts corn in cutting_board0
      t=3  A0 cuts cutting_board0
      t=4  A0 picks up corn_slices from cutting_board0
      t=5  A0 places corn_slices on counter               ← TRIGGER
      t=6..t=26  both agents [NONE]  (21 no-op steps, exceeds window=20)
      t=27 A1 picks up corn_slices from counter            ← Δt=22, outside window
      t=28 A1 puts corn_slices in pot0
      t=29 A1 cooks pot0
      t=30 A1 picks up boiled_corn_slices from pot0
      t=31 A1 fills dish with food from pot0
      t=32 A1 delivers soup
    """
    a0 = [
        {"timestamp": 1, "action": "pickup(corn,ingredient_dispenser)"},
        {"timestamp": 2, "action": "put_obj_in_utensil(cutting_board0)"},
        {"timestamp": 3, "action": "cut(cutting_board0)"},
        {"timestamp": 4, "action": "pickup(corn_slices,cutting_board0)"},
        {"timestamp": 5, "action": "place_obj_on_counter()"},
    ]
    a1 = [
        {"timestamp": 27, "action": "pickup(corn_slices,counter)"},
        {"timestamp": 28, "action": "put_obj_in_utensil(pot0)"},
        {"timestamp": 29, "action": "cook(pot0)"},
        {"timestamp": 30, "action": "pickup(boiled_corn_slices,pot0)"},
        {"timestamp": 31, "action": "fill_dish_with_food(pot0)"},
        {"timestamp": 32, "action": "deliver_soup()"},
    ]
    return build_episode(
        order=order, agent0_actions=a0, agent1_actions=a1,
        score=20, order_finished=[order], total_steps=34,
        order_list=[order],
    )


# ---------------------------------------------------------------------------
# Level-3 reference sequences (baked_bell_pepper_soup: cut → bake → cook → deliver)
# ---------------------------------------------------------------------------

def _scenario_a_level3(order: str = "baked_bell_pepper_soup") -> dict:
    """
    Scenario A (Level 3): post-bake counter handoff of baked_bell_pepper_slices
    between utensils → 1 constructive interdependency.

    Agent 1 fetches the dish early (t=1), then after accepting the handoff
    puts the slices in pot, cooks, picks up the dish again before filling.

    Timeline:
      t=1  A0 picks up bell_pepper from dispenser;  A1 picks up dish from dish_dispenser
      t=2  A0 puts bell_pepper in cutting_board0
      t=3  A0 cuts cutting_board0
      t=4  A0 picks up bell_pepper_slices from cutting_board0
      t=5  A0 puts bell_pepper_slices in oven0
      t=6  A0 bakes oven0
      t=7  A0 picks up baked_bell_pepper_slices from oven0
      t=8  A0 places baked_bell_pepper_slices on counter     ← TRIGGER
      t=9  A1 picks up baked_bell_pepper_slices from counter ← ACCEPTANCE (Δt=1)
      t=10 A1 puts baked_bell_pepper_slices in pot0
      t=11 A1 cooks pot0
      t=12 A1 picks up dish from dish_dispenser
      t=13 A1 fills dish with food from pot0
      t=14 A1 delivers soup
    """
    a0 = [
        {"timestamp": 1,  "action": "pickup(bell_pepper,ingredient_dispenser)"},
        {"timestamp": 2,  "action": "put_obj_in_utensil(cutting_board0)"},
        {"timestamp": 3,  "action": "cut(cutting_board0)"},
        {"timestamp": 4,  "action": "pickup(bell_pepper_slices,cutting_board0)"},
        {"timestamp": 5,  "action": "put_obj_in_utensil(oven0)"},
        {"timestamp": 6,  "action": "bake(oven0)"},
        {"timestamp": 7,  "action": "pickup(baked_bell_pepper_slices,oven0)"},
        {"timestamp": 8,  "action": "place_obj_on_counter()"},
    ]
    a1 = [
        {"timestamp": 1,  "action": "pickup(dish,dish_dispenser)"},
        {"timestamp": 9,  "action": "pickup(baked_bell_pepper_slices,counter)"},
        {"timestamp": 10, "action": "put_obj_in_utensil(pot0)"},
        {"timestamp": 11, "action": "cook(pot0)"},
        {"timestamp": 12, "action": "pickup(dish,dish_dispenser)"},
        {"timestamp": 13, "action": "fill_dish_with_food(pot0)"},
        {"timestamp": 14, "action": "deliver_soup()"},
    ]
    return build_episode(
        order=order, agent0_actions=a0, agent1_actions=a1,
        score=20, order_finished=[order], total_steps=16,
        order_list=[order],
    )


def _scenario_b_level3(order: str = "baked_bell_pepper_soup") -> dict:
    """
    Scenario B (Level 3): Agent 0 does full pipeline alone, no counter handoff.
    Expected result: 0 interdependencies.

    Timeline:
      t=1  A0 picks up bell_pepper from dispenser
      t=2  A0 puts bell_pepper in cutting_board0
      t=3  A0 cuts cutting_board0
      t=4  A0 picks up bell_pepper_slices from cutting_board0
      t=5  A0 puts bell_pepper_slices in oven0
      t=6  A0 bakes oven0
      t=7  A0 picks up baked_bell_pepper_slices from oven0
      t=8  A0 puts baked_bell_pepper_slices in pot0
      t=9  A0 cooks pot0
      t=10 A0 picks up dish from dish_dispenser
      t=11 A0 fills dish with food from pot0
      t=12 A0 delivers soup
    """
    a0 = [
        {"timestamp": 1,  "action": "pickup(bell_pepper,ingredient_dispenser)"},
        {"timestamp": 2,  "action": "put_obj_in_utensil(cutting_board0)"},
        {"timestamp": 3,  "action": "cut(cutting_board0)"},
        {"timestamp": 4,  "action": "pickup(bell_pepper_slices,cutting_board0)"},
        {"timestamp": 5,  "action": "put_obj_in_utensil(oven0)"},
        {"timestamp": 6,  "action": "bake(oven0)"},
        {"timestamp": 7,  "action": "pickup(baked_bell_pepper_slices,oven0)"},
        {"timestamp": 8,  "action": "put_obj_in_utensil(pot0)"},
        {"timestamp": 9,  "action": "cook(pot0)"},
        {"timestamp": 10, "action": "pickup(dish,dish_dispenser)"},
        {"timestamp": 11, "action": "fill_dish_with_food(pot0)"},
        {"timestamp": 12, "action": "deliver_soup()"},
    ]
    a1: list = []
    return build_episode(
        order=order, agent0_actions=a0, agent1_actions=a1,
        score=20, order_finished=[order], total_steps=14,
        order_list=[order],
    )


def _scenario_c_level3(order: str = "baked_bell_pepper_soup") -> dict:
    """
    Scenario C (Level 3): counter handoff BUT pickup is 27 timesteps later
    (Δt=27 > window=30 in the spec) → should detect 0 interdependencies.

    Timeline:
      t=1  A0 picks up bell_pepper from dispenser
      t=2  A0 puts bell_pepper in cutting_board0
      t=3  A0 cuts cutting_board0
      t=4  A0 picks up bell_pepper_slices from cutting_board0
      t=5  A0 puts bell_pepper_slices in oven0
      t=6  A0 bakes oven0
      t=7  A0 picks up baked_bell_pepper_slices from oven0
      t=8  A0 places baked_bell_pepper_slices on counter   ← TRIGGER
      t=9..t=34  both agents [NONE]  (26 no-op steps)
      t=35 A1 picks up baked_bell_pepper_slices from counter ← Δt=27, outside window
      t=36 A1 puts baked_bell_pepper_slices in pot0
      t=37 A1 cooks pot0
      t=38 A1 picks up dish from dish_dispenser
      t=39 A1 fills dish with food from pot0
      t=40 A1 delivers soup
    """
    a0 = [
        {"timestamp": 1,  "action": "pickup(bell_pepper,ingredient_dispenser)"},
        {"timestamp": 2,  "action": "put_obj_in_utensil(cutting_board0)"},
        {"timestamp": 3,  "action": "cut(cutting_board0)"},
        {"timestamp": 4,  "action": "pickup(bell_pepper_slices,cutting_board0)"},
        {"timestamp": 5,  "action": "put_obj_in_utensil(oven0)"},
        {"timestamp": 6,  "action": "bake(oven0)"},
        {"timestamp": 7,  "action": "pickup(baked_bell_pepper_slices,oven0)"},
        {"timestamp": 8,  "action": "place_obj_on_counter()"},
    ]
    a1 = [
        {"timestamp": 35, "action": "pickup(baked_bell_pepper_slices,counter)"},
        {"timestamp": 36, "action": "put_obj_in_utensil(pot0)"},
        {"timestamp": 37, "action": "cook(pot0)"},
        {"timestamp": 38, "action": "pickup(dish,dish_dispenser)"},
        {"timestamp": 39, "action": "fill_dish_with_food(pot0)"},
        {"timestamp": 40, "action": "deliver_soup()"},
    ]
    return build_episode(
        order=order, agent0_actions=a0, agent1_actions=a1,
        score=20, order_finished=[order], total_steps=42,
        order_list=[order],
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def generate_all(output_dir: Optional[str] = None) -> List[str]:
    """
    Generate all test logs and return their file paths.
    Default output directory: <repo_root>/test_data/
    """
    if output_dir is None:
        output_dir = os.path.join(
            os.path.dirname(__file__), "..", "test_data"
        )

    paths = []
    for order, task in LEVEL1_TASKS.items():
        for label, fn in [("scenario_A", _scenario_a),
                          ("scenario_B", _scenario_b),
                          ("scenario_C", _scenario_c)]:
            episode = fn(task, order)
            path = save_episode(episode, order, label, output_dir)
            paths.append(path)
            print(f"  Generated: {path}")

    return paths


if __name__ == "__main__":
    print("Generating synthetic test logs for Level-1 tasks …\n")
    paths = generate_all()
    print(f"\n{len(paths)} files created.")

    # --- Level-2 scenarios (boiled_corn_slices) ---
    print("\nGenerating synthetic test logs for Level-2 tasks …\n")
    _LEVEL2_ORDER = "boiled_corn_slices"
    _level2_output_dir = os.path.join(
        os.path.dirname(__file__), "..", "test_data", _LEVEL2_ORDER
    )
    os.makedirs(_level2_output_dir, exist_ok=True)

    for suffix, fn in [
        ("scenario_A_level2", _scenario_a_level2),
        ("scenario_B_level2", _scenario_b_level2),
        ("scenario_C_level2", _scenario_c_level2),
    ]:
        episode = fn(_LEVEL2_ORDER)
        fpath = os.path.join(
            _level2_output_dir, f"experiment_test_{suffix}.json"
        )
        with open(fpath, "w") as _f:
            json.dump(episode, _f, indent=2)
        print(f"  Generated: {fpath}")
        paths.append(fpath)

    print(f"\n{len(paths)} total files created.")

    # --- Level-3 scenarios (baked_bell_pepper_soup) ---
    print("\nGenerating synthetic test logs for Level-3 tasks …\n")
    _LEVEL3_ORDER = "baked_bell_pepper_soup"
    _level3_output_dir = os.path.join(
        os.path.dirname(__file__), "..", "test_data", _LEVEL3_ORDER
    )
    os.makedirs(_level3_output_dir, exist_ok=True)

    for suffix, fn in [
        ("scenario_A_level3", _scenario_a_level3),
        ("scenario_B_level3", _scenario_b_level3),
        ("scenario_C_level3", _scenario_c_level3),
    ]:
        episode = fn(_LEVEL3_ORDER)
        fpath = os.path.join(
            _level3_output_dir, f"experiment_test_{suffix}.json"
        )
        with open(fpath, "w") as _f:
            json.dump(episode, _f, indent=2)
        print(f"  Generated: {fpath}")
        paths.append(fpath)

    print(f"\n{len(paths)} total files created.")
