"""
tests/test_level2_smoke.py
--------------------------
Smoke tests for Level 2 (slicing) interdependence detection.

Scenario A: post-cut counter handoff    → 1 constructive, density=1.0
Scenario B: no handoff                  → 0 interdependencies
Scenario C: handoff outside window=20   → 0 interdependencies
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from collab_log_parser import CollabEpisode
from collab_log_to_symbolic import build_symbolic_trace
from detect_interdependence import detect_interdependencies

TEST_DATA = os.path.join(os.path.dirname(__file__), "..", "test_data", "boiled_corn_slices")
WINDOW_L2 = 20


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
    assert result.accepted_dependency_rate == 1.0


def test_scenario_A_lineage_constructive():
    """
    Verify that ingredient_ids chain (corn → corn_slices → boiled_corn_slices)
    is correctly traced and the handoff is classified constructive, not irrelevant.
    """
    result = _load("scenario_A_level2")
    events_classified = [e for e in result.events if e.category == "constructive"]
    assert len(events_classified) == 1
    obj_type = events_classified[0].obj_type
    assert "corn" in obj_type or "slices" in obj_type, \
        f"Expected corn/slices object type, got: {obj_type}"
