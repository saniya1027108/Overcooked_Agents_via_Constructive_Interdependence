# Level 2 Interdependence Analysis — Design Document

**Date:** 2026-03-28
**Status:** Approved
**Author:** Ashish Rajshekhar + Claude

---

## Context

Level 1 (5 tasks × 6 episodes = 30 runs) is complete and validated. All 30/30
episodes succeeded. The interdependence analyzer correctly detects counter-mediated
handoffs and classifies them as constructive / looping / irrelevant using a
10-timestep accepted-dependency window.

Level 2 adds a **cutting board step** before cooking, creating a two-stage pipeline
and more counter-handoff opportunities per episode.

---

## Level Taxonomy (from convert_result.py)

| Level | Tasks | Pipeline |
|-------|-------|----------|
| level_1 | baked_bell_pepper, baked_sweet_potato, boiled_egg, boiled_mushroom, boiled_sweet_potato | pickup → cook/bake → fill_dish → deliver |
| level_2 | baked_potato_slices, baked_pumpkin_slices, boiled_corn_slices, boiled_green_bean_slices, boiled_potato_slices | pickup → **cut** → cook/bake → fill_dish → deliver |
| level_3–6 | soups, stews, patties | deferred to future phases |

---

## Design: Option B — Level-Aware Config + Unified Runner

### Core change: LEVEL_CONFIG table in run_analysis.py

```python
LEVEL_CONFIG = {
    "level_1": {
        "tasks":  ["baked_bell_pepper", "baked_sweet_potato",
                   "boiled_egg", "boiled_mushroom", "boiled_sweet_potato"],
        "window": 10,
    },
    "level_2": {
        "tasks":  ["baked_potato_slices", "baked_pumpkin_slices",
                   "boiled_corn_slices", "boiled_green_bean_slices",
                   "boiled_potato_slices"],
        "window": 20,
    },
}
```

`run_analysis.py` resolves `level` and `window` for every episode automatically.
Window rationale: Level 2 tasks are ~30–40% longer than Level 1 (~32–38 steps vs
~22–28 steps), so the window is scaled proportionally from 10 → 20 timesteps.

### No changes required to symbolic mapper

`collab_log_to_symbolic.py` already handles cutting board correctly:
- `put_obj_in_utensil(cutting_board0)` → ACT_PUT_UTENSIL ✓
- `cut(cutting_board0)` → ACT_UTENSIL_OP ✓
- `pickup(potato_slices, cutting_board0)` → ACT_PICKUP_UTENSIL, inherits ingredient_ids ✓

Lineage chain: `potato(id=x) → potato_slices(ingredient_ids=[x]) → baked_potato_slices(ingredient_ids=[x])` — constructive check via ingredient_ids works end-to-end.

### New CSV columns

| Column | Type | Description |
|--------|------|-------------|
| `level` | str | "level_1" or "level_2" |
| `accepted_window` | int | 10 (L1) or 20 (L2) — makes comparisons explicit |

### Output files

| File | Contents |
|------|----------|
| `results/level2_results.csv` | Level 2 episodes only |
| `results/all_levels_results.csv` | Level 1 + Level 2 merged |

---

## Option C — Pipeline Stage Annotation (deferred, post smoke-test)

After Level 2 runs pass smoke tests, add `pipeline_stage` annotation to
`InterdependenceEvent`:

```python
@dataclass
class InterdependenceEvent:
    ...
    pipeline_stage: str  # "pre_cut" | "post_cut" | "pre_cook" | "delivery_prep"
```

Stage definitions:
- `pre_cut`: raw ingredient (e.g. potato) crosses the counter
- `post_cut`: sliced ingredient (e.g. potato_slices) crosses the counter
- `pre_cook`: cooked/sliced item crosses counter before dish fill
- `delivery_prep`: dish crosses counter before delivery

Detection: infer from `obj.obj_type` at the time of the counter placement event.

This enables the publishable insight: **did agents collaborate before or after the
slicing step?** Pre-cut handoffs = parallel division of labor. Post-cut handoffs =
sequential pipeline.

---

## What Does NOT Change

- `detect_interdependence.py` — `accepted_window` is already a parameter
- `collab_log_to_symbolic.py` — no changes needed
- `summarize_interdependence.py` — no changes needed
- `tests/` — existing Level 1 smoke tests remain green

---

## Success Criteria

1. All 30 Level 2 episodes run without errors
2. `level` and `accepted_window` columns appear correctly in CSV
3. `results/all_levels_results.csv` merges L1 + L2 cleanly
4. Existing Level 1 results are reproducible with `window=10`
5. Smoke test suite passes (unit tests + generated test logs)
