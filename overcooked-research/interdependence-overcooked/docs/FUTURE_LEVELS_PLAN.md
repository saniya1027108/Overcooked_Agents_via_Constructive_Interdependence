# Future Implementation Plan: Levels 4–6
## Interdependence Analysis — Collab-Overcooked

**Last updated:** 2026-03-28
**Prerequisites:** Levels 1–3 complete, 120 episodes analyzed, 18 tests passing.

---

## Quick Reference

| Level | Tasks | Key New Challenge | Architecture Change | Window | Est. Cost |
|-------|-------|------------------|--------------------|--------|-----------|
| **L4** | 5 stew tasks | 2 ingredients in same pot | Utensil vector state | 30 | ~$4 |
| **L5** | 5 mashed patty tasks | Blender transform (boiled → mashed) | Blender op + L4 base | 50 | ~$5 |
| **L6** | 5 complex patty tasks | 3-ingredient oven merge | L5 base | 60 | ~$5 |

---

## Level 4 — Stew Tasks (2-ingredient pot)

### Tasks
```
sliced_bell_pepper_and_corn_stew
sliced_bell_pepper_and_lentil_stew
sliced_eggplant_and_chickpea_stew
sliced_pumpkin_and_chickpea_stew
sliced_zucchini_and_chickpea_stew
```

### Pipeline
```
Agent 0: pickup(A) → cut(chopping_board) → pickup(A_slices) → put_in_pot(A_slices)
Agent 1: pickup(B) → put_in_pot(B)
Both:    cook(pot) → pickup(dish) → fill_dish_with_food(pot) → deliver_soup()
```

### Why This Needs an Architecture Change

The current `WorldStateSimulator` in `collab_log_to_symbolic.py` stores utensil
contents as a **scalar**:

```python
# Current (BROKEN for L4):
self.utensil_objects: Dict[str, Optional[ObjInstance]] = {}

# When Agent 0 puts A_slices into pot0:
self.utensil_objects["pot0"] = A_slices_obj  # ✅ stored

# When Agent 1 puts B into pot0:
self.utensil_objects["pot0"] = B_obj         # ❌ A_slices_obj is LOST
```

This means ingredient lineage is silently dropped. When the dish is filled,
only B's `ingredient_ids` survive — A's contribution is invisible to the
constructive classification.

### Required Fix: Utensil Vector State

**File:** `src/collab_log_to_symbolic.py`

**Change 1 — WorldStateSimulator.__init__:**
```python
# Before:
self.utensil_objects: Dict[str, Optional[ObjInstance]] = {}

# After:
self.utensil_objects: Dict[str, List[ObjInstance]] = {}
```

**Change 2 — ACT_PUT_UTENSIL (append, not overwrite):**
```python
# Before:
self.utensil_objects[utensil] = obj

# After:
self.utensil_objects.setdefault(utensil, []).append(obj)
```

**Change 3 — ACT_PICKUP_UTENSIL (union ingredient_ids from all contents):**
```python
# Before:
in_utensil = self.utensil_objects.get(utensil)
if in_utensil:
    obj = ObjInstance(obj_id=new_id, obj_type=item_type,
                      ingredient_ids=list(in_utensil.ingredient_ids))
    self.utensil_objects[utensil] = None

# After:
contents = self.utensil_objects.get(utensil, [])
if contents:
    all_ingredient_ids = list(set(
        iid for o in contents for iid in (o.ingredient_ids or [])
    ))
    obj = ObjInstance(obj_id=new_id, obj_type=item_type,
                      ingredient_ids=all_ingredient_ids)
    self.utensil_objects[utensil] = []   # clear after pickup
```

**Change 4 — ACT_FILL_DISH (union from utensil list):**
```python
# Before:
food = self.utensil_objects.get(utensil)
if food and held:
    combined = ObjInstance(
        obj_id=new_id,
        obj_type=f"filled_{food.obj_type}",
        ingredient_ids=list(set(
            (held.ingredient_ids or []) + (food.ingredient_ids or [])
        )),
    )
    self.utensil_objects[utensil] = None

# After:
contents = self.utensil_objects.get(utensil, [])
if contents and held:
    all_ingredient_ids = list(set(
        iid
        for o in ([held] + contents)
        for iid in (o.ingredient_ids or [])
    ))
    primary_food = contents[-1]   # use last-placed for type naming
    combined = ObjInstance(
        obj_id=new_id,
        obj_type=f"filled_{primary_food.obj_type}",
        ingredient_ids=all_ingredient_ids,
    )
    self.utensil_objects[utensil] = []
    self.agent_holding[agent_id] = combined
```

**Change 5 — ACT_UTENSIL_OP (pass utensil contents, not single obj):**
```python
# Before:
obj = self.utensil_objects.get(utensil)

# After:
contents = self.utensil_objects.get(utensil, [])
obj = contents[-1] if contents else None   # representative object for event logging
```

### Backward Compatibility

L1–L3 only ever put ONE ingredient into a utensil, so the vector change is
fully backward-compatible: `[single_item]` behaves identically to `single_item`
for all existing tests.

**Verification:** Run `python3 -m pytest tests/ -v` after the change — all 18
existing tests must still pass.

### LEVEL_CONFIG Addition

```python
"level_4": {
    "tasks": [
        "sliced_bell_pepper_and_corn_stew",
        "sliced_bell_pepper_and_lentil_stew",
        "sliced_eggplant_and_chickpea_stew",
        "sliced_pumpkin_and_chickpea_stew",
        "sliced_zucchini_and_chickpea_stew",
    ],
    "window": 30,
},
```

### New Tests Required

**File:** `tests/test_level4_smoke.py`

Scenario A: Agent 0 places sliced ingredient on counter → Agent 1 picks up and combines with own ingredient in pot → both ingredient_ids appear in delivery → **constructive × 2** (one for each agent's handoff opportunity)

Scenario B: Both agents put ingredients directly into pot (no counter handoff) → **0 interdependencies**

Scenario C: **Critical new test** — Agent 0 places A_slices on counter, Agent 1 picks up AND Agent 1 also puts own ingredient B directly into pot. Verify both A and B appear in `delivered[0].ingredient_ids`.

**File:** `tests/test_utensil_vector.py`

```python
def test_two_ingredients_union_lineage():
    """Putting 2 ingredients into pot → pickup inherits both ingredient_ids."""

def test_fill_dish_unions_utensil_list():
    """fill_dish_with_food with 2-ingredient pot → all IDs in delivered obj."""

def test_l1_l2_l3_unaffected():
    """Existing single-ingredient cases still work with vector utensil state."""
```

### Running L4 Episodes

```bash
cd /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src
python3 main.py --order sliced_bell_pepper_and_corn_stew --gpt_model gpt-4o --episode 6 &
python3 main.py --order sliced_bell_pepper_and_lentil_stew --gpt_model gpt-4o --episode 6 &
python3 main.py --order sliced_eggplant_and_chickpea_stew --gpt_model gpt-4o --episode 6 &
python3 main.py --order sliced_pumpkin_and_chickpea_stew --gpt_model gpt-4o --episode 6 &
python3 main.py --order sliced_zucchini_and_chickpea_stew --gpt_model gpt-4o --episode 6 &
wait
```

---

## Level 5 — Mashed Patty Tasks (blender transform)

### Tasks
```
mashed_broccoli_and_bean_patty
mashed_carrot_and_chickpea_patty
mashed_cauliflower_and_lentil_patty
mashed_potato_and_pea_patty
mashed_sweet_potato_and_bean_patty
```

### Pipeline
```
pickup(A) → cut(chopping_board) → cook(pot) → put_in_blender → stir(blender) → [mashed_A]
pickup(B) → [raw_B]
mashed_A + raw_B → put_both_in_oven → bake(oven) → fill_dish_with_food(oven) → deliver_soup()
```

### Additional Architecture Change: Blender Transform

`stir(blender0)` currently does nothing to the world state (it's logged as
`ACT_UTENSIL_OP` but has no effect). For L5 it must **transform** the object type.

**File:** `src/collab_log_to_symbolic.py`

In the `ACT_UTENSIL_OP` block, add special handling for blender:

```python
elif name in _UTENSIL_OPS and args:
    action_type = ACT_UTENSIL_OP
    utensil = args[0]
    contents = self.utensil_objects.get(utensil, [])
    obj = contents[-1] if contents else None

    # Special case: blender mashing transforms object type
    if name == "stir" and utensil.startswith("blender") and contents:
        for item in contents:
            # boiled_X_slices → mashed_X  (remove "boiled_" prefix and "_slices" suffix)
            new_type = item.obj_type
            new_type = new_type.replace("boiled_", "mashed_")
            new_type = new_type.replace("_slices", "")
            item.obj_type = new_type
        obj = contents[-1]
```

### LEVEL_CONFIG Addition

```python
"level_5": {
    "tasks": [
        "mashed_broccoli_and_bean_patty",
        "mashed_carrot_and_chickpea_patty",
        "mashed_cauliflower_and_lentil_patty",
        "mashed_potato_and_pea_patty",
        "mashed_sweet_potato_and_bean_patty",
    ],
    "window": 50,
},
```

### New Tests Required

**File:** `tests/test_level5_smoke.py`

Scenario A: Agent 0 mashes ingredient A, places on counter → Agent 1 picks up mashed_A and combines with raw_B in oven → constructive

Critical test: `obj_type` of item crossing counter must be `mashed_X` (not `boiled_X_slices`), confirming the blender transform fired.

```python
def test_blender_transform_changes_obj_type():
    """After stir(blender0), utensil contains mashed_X not boiled_X_slices."""

def test_mashed_lineage_preserved():
    """ingredient_ids survive through: raw → slices → boiled → mashed."""
```

### Running L5 Episodes

```bash
cd /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src
python3 main.py --order mashed_broccoli_and_bean_patty    --gpt_model gpt-4o --episode 6 &
python3 main.py --order mashed_carrot_and_chickpea_patty  --gpt_model gpt-4o --episode 6 &
python3 main.py --order mashed_cauliflower_and_lentil_patty --gpt_model gpt-4o --episode 6 &
python3 main.py --order mashed_potato_and_pea_patty       --gpt_model gpt-4o --episode 6 &
python3 main.py --order mashed_sweet_potato_and_bean_patty --gpt_model gpt-4o --episode 6 &
wait
```

---

## Level 6 — 3-Ingredient Complex Patties

### Tasks
```
potato_carrot_and_onion_patty
romaine_lettuce_pea_and_tomato_patty
sweet_potato_spinach_and_mushroom_patty
taro_bean_and_bell_pepper_patty
zucchini_green_pea_and_onion_patty
```

### Pipeline
```
pickup(A) → cut → cook → mash(blender)     [mashed_A]
pickup(B) → cut                             [B_slices]
pickup(C) →                                 [raw_C]
mashed_A + B_slices + raw_C → bake(oven) → fill_dish → deliver_soup()
```

### No Additional Architecture Change

Level 6 uses the same fixes as L4 (utensil vector) + L5 (blender transform).
The only difference is **3 ingredients** entering the oven instead of 2.
The `setdefault(...).append(...)` pattern in `ACT_PUT_UTENSIL` handles any
number of ingredients automatically.

### LEVEL_CONFIG Addition

```python
"level_6": {
    "tasks": [
        "potato_carrot_and_onion_patty",
        "romaine_lettuce_pea_and_tomato_patty",
        "sweet_potato_spinach_and_mushroom_patty",
        "taro_bean_and_bell_pepper_patty",
        "zucchini_green_pea_and_onion_patty",
    ],
    "window": 60,
},
```

### New Tests Required

**File:** `tests/test_level6_smoke.py`

Critical test: all 3 ingredient_ids appear in `delivered[0].ingredient_ids`.

```python
def test_three_ingredient_lineage():
    """3 ingredients put into oven → all 3 ingredient_ids in delivered obj."""

def test_l6_constructive_multi_agent():
    """Each agent contributing a different ingredient to oven = constructive."""
```

### Running L6 Episodes

```bash
cd /Users/ashishrajshekhar/Desktop/Collab-Overcooked/src
python3 main.py --order potato_carrot_and_onion_patty          --gpt_model gpt-4o --episode 6 &
python3 main.py --order romaine_lettuce_pea_and_tomato_patty   --gpt_model gpt-4o --episode 6 &
python3 main.py --order sweet_potato_spinach_and_mushroom_patty --gpt_model gpt-4o --episode 6 &
python3 main.py --order taro_bean_and_bell_pepper_patty        --gpt_model gpt-4o --episode 6 &
python3 main.py --order zucchini_green_pea_and_onion_patty     --gpt_model gpt-4o --episode 6 &
wait
```

---

## Option C: Pipeline Stage Annotation (All Levels)

After L4–L6 are validated, add `pipeline_stage` to `InterdependenceEvent`:

```python
@dataclass
class InterdependenceEvent:
    ...
    pipeline_stage: str  # "pre_cut" | "post_cut" | "post_bake" | "post_cook" | "delivery_prep"
```

**Stage inference** from `placed_obj.obj_type` at trigger time:

| obj_type pattern | Stage |
|-----------------|-------|
| raw ingredient (no suffix) | `pre_cut` |
| ends in `_slices` | `post_cut` |
| starts with `baked_` | `post_bake` |
| starts with `boiled_` or `cooked_` | `post_cook` |
| starts with `mashed_` | `post_mash` |
| `filled_` prefix | `delivery_prep` |

**Research payoff:** Annotating stage lets you answer:
> *Did agents divide labour early (one slices while other cooks) or late (one cooks while other delivers)?*

This is the publishable insight: parallel early-stage handoffs = efficient division of labour;
late-stage handoffs = sequential bottleneck.

---

## Implementation Order Summary

```
Step 1:  Implement utensil vector state change (collab_log_to_symbolic.py)
Step 2:  Add tests/test_utensil_vector.py  →  all 18+new tests pass
Step 3:  Add level_4 to LEVEL_CONFIG  (window=30)
Step 4:  Add L4 synthetic scenarios + tests/test_level4_smoke.py
Step 5:  Run 30 L4 episodes  →  analyze  →  validate results
Step 6:  Add blender transform for stir()  (collab_log_to_symbolic.py)
Step 7:  Add level_5 to LEVEL_CONFIG  (window=50)
Step 8:  Add L5 synthetic scenarios + tests/test_level5_smoke.py
Step 9:  Run 30 L5 episodes  →  analyze  →  validate
Step 10: Add level_6 to LEVEL_CONFIG  (window=60)
Step 11: Add L6 synthetic scenarios + tests/test_level6_smoke.py
Step 12: Run 30 L6 episodes  →  analyze  →  validate
Step 13: (Optional) Implement Option C pipeline stage annotation
Step 14: Regenerate all_levels_results.csv  (L1+L2+L3+L4+L5+L6 = 210 episodes)
```

---

## Expected Final Dataset (All Levels)

| Level | Episodes | Total Tokens (est.) | Est. Cost |
|-------|----------|---------------------|-----------|
| L1 | 30 | 295,130 | $1.18 |
| L2 | 60 | 1,094,238 | $4.38 |
| L3 | 30 | 992,259 | $3.97 |
| L4 | 30 | ~1,000,000 | ~$4.00 |
| L5 | 30 | ~1,500,000 | ~$6.00 |
| L6 | 30 | ~1,800,000 | ~$7.20 |
| **Total** | **210** | **~6,681,627** | **~$26.73** |

---

## Files to Modify for L4–L6

| File | Change | When |
|------|--------|------|
| `src/collab_log_to_symbolic.py` | Utensil vector state (5 changes) | Before L4 |
| `src/collab_log_to_symbolic.py` | Blender/stir transform | Before L5 |
| `src/summarize_interdependence.py` | Add L4/L5/L6 to LEVEL_CONFIG | Each level |
| `tests/generate_test_log.py` | Add L4/L5/L6 synthetic scenarios | Each level |
| `tests/test_utensil_vector.py` | New: vector state unit tests | Before L4 |
| `tests/test_level4_smoke.py` | New: L4 smoke tests | Before L4 runs |
| `tests/test_level5_smoke.py` | New: L5 smoke tests | Before L5 runs |
| `tests/test_level6_smoke.py` | New: L6 smoke tests | Before L6 runs |
