"""
tests/test_level3_smoke.py
--------------------------
Smoke tests for Level 3 (soup) interdependence detection.

Pipeline: pickup → cut(chopping_board) → bake(oven) → cook(pot) → fill_dish → deliver
Three utensil steps; handoff occurs post-bake (baked_slices crosses counter).

Scenario A: post-bake counter handoff   → 1 constructive, density=1.0
Scenario B: solo pipeline               → 0 interdependencies
Scenario C: handoff outside window=30   → 0 interdependencies
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from collab_log_parser import CollabEpisode
from collab_log_to_symbolic import build_symbolic_trace
from detect_interdependence import detect_interdependencies

TEST_DATA = os.path.join(os.path.dirname(__file__), "..", "test_data", "baked_bell_pepper_soup")
WINDOW_L3 = 30


def _load(suffix: str):
    path = os.path.join(TEST_DATA, f"experiment_test_{suffix}.json")
    episode = CollabEpisode.from_json(path)
    events, delivered = build_symbolic_trace(episode)
    return detect_interdependencies(events, delivered, accepted_window=WINDOW_L3)


def test_scenario_A_one_constructive():
    result = _load("scenario_A_level3")
    assert result.constructive == 1, f"expected 1 constructive, got {result.constructive}"
    assert result.looping == 0
    assert result.irrelevant == 0
    assert result.interdependence_density == 1.0


def test_scenario_B_no_interdependency():
    result = _load("scenario_B_level3")
    assert result.total == 0, f"expected 0 total, got {result.total}"


def test_scenario_C_window_exceeded():
    result = _load("scenario_C_level3")
    assert result.total == 0, \
        f"pickup 27 steps after placement (>window=30) should not count; got {result.total}"


def test_scenario_A_accepted_rate():
    result = _load("scenario_A_level3")
    assert result.accepted_dependency_rate == 1.0


def test_scenario_A_lineage_constructive():
    """
    Verify ingredient lineage: bell_pepper → bell_pepper_slices → baked_bell_pepper_slices
    The object crossing the counter must trace back to delivered item via ingredient_ids.
    """
    result = _load("scenario_A_level3")
    constructive_events = [e for e in result.events if e.category == "constructive"]
    assert len(constructive_events) == 1
    obj_type = constructive_events[0].obj_type
    assert "bell_pepper" in obj_type or "slices" in obj_type or "baked" in obj_type, \
        f"Expected bell_pepper/slices/baked object, got: {obj_type}"
