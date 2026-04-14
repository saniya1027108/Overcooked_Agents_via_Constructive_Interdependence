# Interdependence Analysis for Collab-Overcooked
## Project Documentation — 2026-03-28

---

## 1. Project Overview

This project adds a **post-hoc symbolic interdependence auditor** on top of the
[Collab-Overcooked](https://github.com/YusaeMeow/Collab-Overcooked) LLM-agent
benchmark. The analysis pipeline is inspired by the dependency-detection methodology
in [Upasana et al.'s coop-eval-user-study](https://github.com/upasana27/coop-eval-user-study),
adapted to work with Collab-Overcooked's log format and extended action vocabulary.

### Research Question

> Do Collab-Overcooked's existing process metrics (F1, TES, redundancy, collaboration
> initiation/response) fully capture the *structural* interdependence between agents,
> or does symbolic dependency analysis reveal additional signal?

### Core Insight

The shared counter is the only handoff space between agents. A **structural
interdependency** occurs when:

- Agent A places an object on the counter → **trigger**
- Agent B picks it up within a time window → **acceptance**
- The object contributes to a delivered order → **constructive**

---

## 2. Repository Structure

```
interdependence-overcooked/
├── run_analysis.py                   # CLI entry point
├── src/
│   ├── collab_log_parser.py          # Parses experiment_*.json → CollabEpisode
│   ├── collab_log_to_symbolic.py     # Converts episode to symbolic trace (SymbolicEvents)
│   ├── detect_interdependence.py     # Detects & classifies counter-mediated dependencies
│   └── summarize_interdependence.py  # Walks log dir, runs analysis, writes CSV
├── tests/
│   ├── generate_test_log.py          # Generates synthetic test logs (L1, L2, L3)
│   ├── test_level_config.py          # 8 unit tests for LEVEL_CONFIG resolution
│   ├── test_level2_smoke.py          # 5 smoke tests — Level 2 (cutting board lineage)
│   └── test_level3_smoke.py          # 5 smoke tests — Level 3 (3-utensil pipeline)
├── test_data/
│   ├── boiled_egg/                   # L1 synthetic scenarios (A/B/C)
│   ├── boiled_corn_slices/           # L2 synthetic scenarios (A/B/C)
│   └── baked_bell_pepper_soup/       # L3 synthetic scenarios (A/B/C)
├── results/
│   ├── level1_results.csv
│   ├── level2_results.csv
│   ├── level3_results.csv
│   └── all_levels_results.csv        # Unified L1+L2+L3 (120 episodes)
└── docs/
    ├── plans/                        # Design docs (brainstorming → implementation plans)
    ├── PROJECT_DOCUMENTATION.md      # ← this file
    └── FUTURE_LEVELS_PLAN.md         # Level 4–6 implementation plan
```

---

## 3. Architecture

### 3.1 Pipeline

```
Collab-Overcooked experiment_*.json
         │
         ▼
collab_log_parser.py → CollabEpisode
         │
         ▼
collab_log_to_symbolic.py → List[SymbolicEvent], List[ObjInstance (delivered)]
         │
         ▼
detect_interdependence.py → InterdependenceResult
         │
         ▼
summarize_interdependence.py → CSV row
```

### 3.2 Key Data Structures

**ObjInstance** — a tracked object with stable lineage:
```python
@dataclass
class ObjInstance:
    obj_id: str             # unique ID (e.g. "egg_001")
    obj_type: str           # current type (e.g. "boiled_egg")
    ingredient_ids: List[str]  # raw ingredient IDs that produced this object
```

**SymbolicEvent** — one completed agent action:
```python
@dataclass
class SymbolicEvent:
    timestamp: int
    agent_id: int
    action_str: str
    action_type: str        # ACT_PICKUP_COUNTER, ACT_PLACE_COUNTER, etc.
    obj: ObjInstance
    effects: Dict[str, ObjInstance]       # objects placed into shared space
    preconditions: Dict[str, ObjInstance] # objects consumed from shared space
```

**InterdependenceResult** — per-episode output:
```python
@dataclass
class InterdependenceResult:
    constructive: int            # accepted handoffs that contributed to delivery
    non_constructive: int        # (rare) accepted but didn't contribute
    looping: int                 # giver re-acquired or receiver already held obj
    irrelevant: int              # accepted but obj never delivered
    total_triggered_placements: int  # all counter placements (accepted or not)

    # Derived metrics:
    # interdependence_density    = constructive / total_accepted
    # accepted_dependency_rate   = total_accepted / total_triggered_placements
```

### 3.3 Constructive Classification Logic

A counter handoff is **constructive** if all three conditions hold:
1. **Goal-reaching** — `obj.ingredient_ids` intersects with delivered items' lineage
2. **Not giver-loop** — giver did not re-acquire the object after placing it
3. **Not receiver-loop** — receiver did not hold the object before picking it up

Otherwise classified as **looping** (condition 2 or 3 fails) or **irrelevant** (condition 1 fails).

### 3.4 Level Configuration

```python
LEVEL_CONFIG = {
    "level_1": { "tasks": [...], "window": 10 },
    "level_2": { "tasks": [...], "window": 20 },
    "level_3": { "tasks": [...], "window": 30 },
}
```

The `accepted_window` (timesteps) is proportionally scaled to task complexity.
A counter pickup is only an "accepted dependency" if it occurs within this window
of the corresponding placement.

---

## 4. Level Taxonomy

| Level | Description | Pipeline | Window | Status |
|-------|-------------|----------|--------|--------|
| **L1** | Single-ingredient, single utensil | pickup → cook/bake → fill_dish → deliver | 10 | ✅ Complete |
| **L2** | + Cutting board (slices) | pickup → cut → cook/bake → fill_dish → deliver | 20 | ✅ Complete |
| **L3** | 3-utensil soup pipeline | pickup → cut → bake → cook(pot) → fill_dish → deliver | 30 | ✅ Complete |
| **L4** | 2-ingredient stew (architecture change needed) | pickup(A) + pickup(B) → cook(A+B) → fill_dish → deliver | 30 | 🔲 Planned |
| **L5** | Mashed patties (blender transform) | pickup(A) → cut → cook → mash(blender) + pickup(B) → bake → deliver | 50 | 🔲 Planned |
| **L6** | 3-ingredient complex patties | 3-ingredient pipeline + blender | 60 | 🔲 Planned |

---

## 5. Experimental Results

### 5.1 Episodes Run

| Level | Tasks | Episodes | Model | All Succeeded |
|-------|-------|----------|-------|---------------|
| L1 | 5 | 30 | gpt-4o | ✅ 30/30 |
| L2 | 5 | 60 | gpt-4o | ✅ 60/60 |
| L3 | 5 | 30 | gpt-4o | ✅ 30/30 |
| **Total** | **15** | **120** | gpt-4o | ✅ **120/120** |

### 5.2 Interdependence Metrics by Level

| Level | Constructive/ep | Triggered/ep | Int. Density | Acc. Dep. Rate | Window |
|-------|----------------|-------------|--------------|----------------|--------|
| L1 | 1.00 | 2.03 | 0.961 | 0.658 | 10 |
| L2 | 1.00 | 1.90 | 0.983 | 0.676 | 20 |
| L3 | **1.87** | **4.13** | 0.894 | **0.712** | 30 |

### 5.3 Per-Task Breakdown

| Level | Task | N | Constructive | Triggered | Density | Acc.Rate |
|-------|------|---|-------------|-----------|---------|---------|
| L1 | baked_bell_pepper | 6 | 1.00 | 1.67 | 1.000 | 0.722 |
| L1 | baked_sweet_potato | 6 | 1.00 | 2.17 | 1.000 | 0.597 |
| L1 | boiled_egg | 6 | 1.00 | 2.00 | 1.000 | 0.625 |
| L1 | boiled_mushroom | 6 | 1.00 | 2.33 | 0.806 | 0.733 |
| L1 | boiled_sweet_potato | 6 | 1.00 | 2.00 | 1.000 | 0.611 |
| L2 | baked_potato_slices | 12 | 1.00 | 1.58 | 1.000 | 0.736 |
| L2 | baked_pumpkin_slices | 12 | 1.00 | 2.08 | 0.958 | 0.632 |
| L2 | boiled_corn_slices | 12 | 1.00 | 2.00 | 1.000 | 0.646 |
| L2 | boiled_green_bean_slices | 12 | 1.00 | 2.00 | 0.958 | 0.674 |
| L2 | boiled_potato_slices | 12 | 1.00 | 1.83 | 1.000 | 0.694 |
| L3 | baked_bell_pepper_soup | 6 | 2.00 | 3.67 | 1.000 | 0.719 |
| L3 | baked_carrot_soup | 6 | 1.67 | 4.33 | 0.833 | 0.822 |
| L3 | baked_mushroom_soup | 6 | 2.00 | 4.00 | 1.000 | 0.561 |
| L3 | baked_potato_soup | 6 | 2.00 | 4.50 | 0.900 | 0.690 |
| L3 | baked_pumpkin_soup | 6 | 1.67 | 4.17 | 0.736 | 0.769 |

### 5.4 Key Findings

1. **L1 → L2 (adding slicing):** No increase in constructive interdependencies per episode (both = 1.00). The cutting board adds steps but agents still use only one counter handoff. Interdependence density *improves* slightly (0.961 → 0.983) — agents are more targeted.

2. **L2 → L3 (adding soup stage):** Constructive interdependencies nearly double (1.00 → 1.87). The 3-stage pipeline creates two meaningful handoff windows per episode — agents can split work at the pre-bake OR pre-cook stage. Triggered placements jump from 1.90 to 4.13, reflecting greater counter activity.

3. **Accepted dependency rate increases with complexity** (0.658 → 0.676 → 0.712). Larger windows capture more valid handoffs; agents exploit more handoff opportunities as pipelines lengthen.

4. **100% task success across all 120 episodes** — gpt-4o solves all L1–L3 tasks reliably.

---

## 6. Token Usage & Cost

| Level | Episodes | API Calls | Total Tokens | Correction Tokens | Est. Cost | Cost/Episode |
|-------|----------|-----------|-------------|-------------------|-----------|-------------|
| L1 | 30 | 523 | 295,130 | 49,528 | $1.18 | $0.039 |
| L2 | 60 | 1,856 | 1,094,238 | 146,859 | $4.38 | $0.073 |
| L3 | 30 | 1,584 | 992,259 | 131,587 | $3.97 | $0.132 |
| **Total** | **120** | **3,963** | **2,381,627** | **327,974** | **$9.53** | **$0.079** |

**Pricing:** GPT-4o at $2.50/1M input · $10.00/1M output (80/20 split estimate).

Token scaling per episode: L1 = 9,837 · L2 = 18,237 · L3 = 33,075 (roughly 1.85× per level).

**Projection:** L4–L6 (30 episodes each, similar token density to L3): ~$4–5 per level, ~$12–15 total additional.

---

## 7. Test Suite

| File | Tests | Coverage |
|------|-------|---------|
| `test_level_config.py` | 8 | LEVEL_CONFIG resolution, window values, no duplicates |
| `test_level2_smoke.py` | 5 | L2 constructive/no-handoff/window-exceeded + lineage |
| `test_level3_smoke.py` | 5 | L3 constructive/no-handoff/window-exceeded + lineage |
| **Total** | **18** | **All passing ✅** |

### Synthetic Test Scenario Design

Each level has 3 scenarios:
- **Scenario A** — counter handoff within window → 1 constructive dependency
- **Scenario B** — solo pipeline, no counter handoff → 0 dependencies
- **Scenario C** — counter handoff but pickup exceeds window → 0 dependencies (window boundary test)

---

## 8. How to Run

### Run new episodes
```bash
cd /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src
python3 main.py --order boiled_egg --gpt_model gpt-4o --episode 6
```

### Run interdependence analysis
```bash
cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked

# Specific level only:
python3 run_analysis.py \
    --log_dir ../Collab-Overcooked/src/data/ \
    --level   level_1 \
    --output  results/level1_results.csv

# All levels merged:
python3 run_analysis.py \
    --log_dir ../Collab-Overcooked/src/data/ \
    --output  results/all_levels_results.csv
```

### Run tests
```bash
cd /Users/ashishrajshekhar/Desktop/interdependence-overcooked
python3 -m pytest tests/ -v
```

### Regenerate synthetic test data
```bash
python3 tests/generate_test_log.py
```

---

## 9. Design Decisions & Constraints

| Decision | Rationale |
|----------|-----------|
| Post-hoc analyzer (not runtime) | Avoids runtime stack incompatibility between Collab-Overcooked and Upasana's repo |
| Counter-only handoff detection | The shared counter is the *only* inter-agent handoff space in Collab-Overcooked |
| ingredient_ids lineage chain | Tracks object identity through utensil transformations (raw → sliced → cooked) without full grid state reconstruction |
| Per-level accepted_window | Scales proportionally to task baseline timesteps (L1~16 steps, L2~23, L3~35) |
| Window = 10/20/30 | Chosen as ~0.6× task baseline, validated against synthetic boundary scenarios |
| Start with L1–L3 only | L4+ require architecture change (utensil vector state); kept separate to avoid breaking L1–L3 |

---

## 10. Known Limitations

1. **L4+ not yet supported** — the current utensil state is scalar (`Dict[str, Optional[ObjInstance]]`). Multi-ingredient recipes (stews, patties) require a vector utensil state. See `FUTURE_LEVELS_PLAN.md`.

2. **No Collab process metrics join yet** — the interdependence CSV has not been joined with Collab's own F1/TES/redundancy metrics. This join is the main research deliverable.

3. **Single model (gpt-4o)** — all episodes use gpt-4o. Cross-model comparison (gpt-4o-mini, gpt-4-turbo) not yet run.

4. **Option C (pipeline stage annotation) deferred** — `InterdependenceEvent` does not yet carry a `pipeline_stage` field (pre_cut / post_cut / pre_cook). Planned after L4 validation.
