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


def test_level_3_tasks_have_window_30():
    for task in LEVEL_CONFIG["level_3"]["tasks"]:
        level, window = _resolve_level(task)
        assert level == "level_3", f"{task} should be level_3"
        assert window == 30, f"{task} window should be 30"


def test_level_3_has_5_tasks():
    assert len(LEVEL_CONFIG["level_3"]["tasks"]) == 5
