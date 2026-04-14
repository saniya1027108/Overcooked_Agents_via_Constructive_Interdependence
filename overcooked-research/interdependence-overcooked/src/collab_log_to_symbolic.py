"""
collab_log_to_symbolic.py
--------------------------
Converts Collab-Overcooked experiment JSON logs into a symbolic trace
suitable for interdependence detection.

Unlike Upasana's rl_to_pddl.py, Collab-Overcooked logs already contain
high-level symbolic action strings (e.g. "pickup(egg,counter)"), so no
grid-navigation reconstruction is needed. Instead, we simulate object
identity (who holds what, what is on the counter) purely from the
ordered total_action_list.

Output: (List[SymbolicEvent], List[ObjInstance])
  - SymbolicEvents: one per completed action, with effects / preconditions
  - delivered: list of ObjInstances that reached the delivery station
"""

import re
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Tuple

from collab_log_parser import CollabEpisode, AgentAction


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ObjInstance:
    """
    A tracked object instance with a stable unique ID.

    ingredient_ids carries the lineage: the obj_ids of the raw ingredients
    that eventually produced this object (survives cooking/processing).
    This lets us check whether a delivered item was built from a specific
    ingredient that crossed the counter.
    """
    obj_id: str
    obj_type: str
    ingredient_ids: List[str] = field(default_factory=list)


@dataclass
class SymbolicEvent:
    """
    One completed action, enriched with shared-space interactions.

    effects:      objects this action placed into shared space (counter / utensil)
                  {location_key: ObjInstance}
    preconditions: objects this action consumed from shared space
                  {location_key: ObjInstance}
    """
    timestamp: int
    agent_id: int
    action_str: str
    action_type: str
    obj: Optional[ObjInstance]
    effects: Dict[str, ObjInstance] = field(default_factory=dict)
    preconditions: Dict[str, ObjInstance] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Action type constants
# ---------------------------------------------------------------------------

ACT_PICKUP_DISPENSER = "pickup_from_dispenser"   # pickup(X, ingredient_dispenser / dish_dispenser)
ACT_PICKUP_COUNTER   = "pickup_from_counter"     # pickup(X, counter)
ACT_PICKUP_UTENSIL   = "pickup_from_utensil"     # pickup(X, pot0 / oven0 / ...)
ACT_PLACE_COUNTER    = "place_on_counter"        # place_obj_on_counter()
ACT_PUT_UTENSIL      = "put_in_utensil"          # put_obj_in_utensil(utensil)
ACT_UTENSIL_OP       = "utensil_operation"       # cook() / bake() / cut() / stir()
ACT_FILL_DISH        = "fill_dish_with_food"     # fill_dish_with_food() / fill_dish_with_food(utensil)
ACT_DELIVER          = "deliver"                 # deliver_soup()
ACT_OTHER            = "other"                   # check_recipe, wait, [NONE], etc.

_UTENSIL_OPS = {"cook", "bake", "cut", "stir"}


# ---------------------------------------------------------------------------
# Action string parser
# ---------------------------------------------------------------------------

def parse_action_str(action_str: str) -> Tuple[str, List[str]]:
    """
    Parse 'pickup(egg, counter)' → ('pickup', ['egg', 'counter']).
    Handles no-arg forms like 'place_obj_on_counter()' → ('place_obj_on_counter', []).
    """
    action_str = action_str.strip()
    m = re.match(r'^(\w+)\((.*)\)$', action_str, re.DOTALL)
    if not m:
        return action_str, []
    name = m.group(1)
    args_str = m.group(2).strip()
    if not args_str:
        return name, []
    return name, [a.strip() for a in args_str.split(',')]


# ---------------------------------------------------------------------------
# World state simulator
# ---------------------------------------------------------------------------

class WorldStateSimulator:
    """
    Simulates Collab-Overcooked world state from high-level action strings.

    Maintains:
      agent_holding    – what each agent currently holds (or None)
      counter_objects  – objects currently on the shared counter {obj_id: ObjInstance}
      utensil_objects  – object currently in each utensil {utensil_name: ObjInstance | None}
      delivered        – list of ObjInstances that were delivered (goal objects)
    """

    def __init__(self):
        self.agent_holding: Dict[int, Optional[ObjInstance]] = {0: None, 1: None}
        # counter_queue: FIFO per object type — earliest placement is picked up first
        self.counter_queue: Dict[str, List[ObjInstance]] = {}      # obj_type → [oldest, ...]
        self.utensil_objects: Dict[str, Optional[ObjInstance]] = {}
        self.delivered: List[ObjInstance] = []
        self._id_counter: Dict[str, int] = {}
        # total counter placements (for accepted_dependency_rate denominator)
        self.total_counter_placements: int = 0

    def _new_id(self, obj_type: str) -> str:
        """Generate a unique ID like 'egg_001' for a new object of the given type."""
        n = self._id_counter.get(obj_type, 0) + 1
        self._id_counter[obj_type] = n
        return f"{obj_type}_{n:03d}"

    def process_action(self, action: AgentAction) -> SymbolicEvent:
        """
        Process one completed action.  Updates world state and returns a
        SymbolicEvent with effects / preconditions populated.
        """
        agent_id = action.agent_id
        ts       = action.timestamp
        raw      = action.action

        name, args = parse_action_str(raw)

        effects:       Dict[str, ObjInstance] = {}
        preconditions: Dict[str, ObjInstance] = {}
        obj:           Optional[ObjInstance]  = None
        action_type = ACT_OTHER

        # ------------------------------------------------------------------
        # pickup(item, source)
        # ------------------------------------------------------------------
        if name == "pickup" and len(args) >= 2:
            item_type = args[0]
            source    = args[1].strip()

            if source in ("ingredient_dispenser", "dish_dispenser"):
                action_type = ACT_PICKUP_DISPENSER
                new_id = self._new_id(item_type)
                obj = ObjInstance(obj_id=new_id, obj_type=item_type, ingredient_ids=[new_id])
                self.agent_holding[agent_id] = obj

            elif source == "counter":
                action_type = ACT_PICKUP_COUNTER
                # Use FIFO queue per type — earliest placement is consumed first
                queue = self.counter_queue.get(item_type, [])
                if queue:
                    obj = queue.pop(0)
                    if not queue:
                        del self.counter_queue[item_type]
                else:
                    # Object not tracked (log starts mid-episode or logging gap)
                    new_id = self._new_id(item_type)
                    obj = ObjInstance(obj_id=new_id, obj_type=item_type, ingredient_ids=[new_id])
                # Always record precondition so hold-timeline and detection work correctly
                preconditions["counter"] = obj
                self.agent_holding[agent_id] = obj

            else:
                # source is a utensil name (e.g. pot0, oven0)
                action_type = ACT_PICKUP_UTENSIL
                utensil = source
                in_utensil = self.utensil_objects.get(utensil)
                if in_utensil:
                    new_id = self._new_id(item_type)
                    # Inherit the ingredient lineage from the raw ingredient(s)
                    obj = ObjInstance(
                        obj_id=new_id,
                        obj_type=item_type,
                        ingredient_ids=list(in_utensil.ingredient_ids),
                    )
                    preconditions[utensil] = in_utensil
                    self.utensil_objects[utensil] = None
                else:
                    new_id = self._new_id(item_type)
                    obj = ObjInstance(obj_id=new_id, obj_type=item_type, ingredient_ids=[new_id])
                self.agent_holding[agent_id] = obj

        # ------------------------------------------------------------------
        # place_obj_on_counter()
        # ------------------------------------------------------------------
        elif name == "place_obj_on_counter":
            action_type = ACT_PLACE_COUNTER
            held = self.agent_holding.get(agent_id)
            if held:
                obj = held
                # Append to the FIFO queue for this object type
                self.counter_queue.setdefault(obj.obj_type, []).append(obj)
                effects["counter"] = obj
                self.agent_holding[agent_id] = None
                self.total_counter_placements += 1
            else:
                # Log inconsistency: place_obj_on_counter with empty hands
                import warnings
                warnings.warn(
                    f"Agent {agent_id} called place_obj_on_counter() at t={ts} "
                    "but was not holding anything — skipping."
                )

        # ------------------------------------------------------------------
        # put_obj_in_utensil(utensil)
        # ------------------------------------------------------------------
        elif name == "put_obj_in_utensil" and args:
            action_type = ACT_PUT_UTENSIL
            utensil = args[0]
            held = self.agent_holding.get(agent_id)
            if held:
                obj = held
                self.utensil_objects[utensil] = obj
                effects[utensil] = obj
                self.agent_holding[agent_id] = None

        # ------------------------------------------------------------------
        # cook / bake / cut / stir (utensil operation — no state change)
        # ------------------------------------------------------------------
        elif name in _UTENSIL_OPS and args:
            action_type = ACT_UTENSIL_OP
            utensil = args[0]
            obj = self.utensil_objects.get(utensil)

        # ------------------------------------------------------------------
        # fill_dish_with_food() or fill_dish_with_food(utensil)
        # ------------------------------------------------------------------
        elif name == "fill_dish_with_food":
            action_type = ACT_FILL_DISH
            utensil = args[0] if args else None
            held = self.agent_holding.get(agent_id)  # agent should be holding a dish
            if utensil:
                food = self.utensil_objects.get(utensil)
                if food and held:
                    new_id = self._new_id("filled_dish")
                    combined = ObjInstance(
                        obj_id=new_id,
                        obj_type=f"filled_{food.obj_type}",
                        ingredient_ids=list(set(
                            (held.ingredient_ids or []) + (food.ingredient_ids or [])
                        )),
                    )
                    # Clear utensil and replace the dish with the filled version
                    self.utensil_objects[utensil] = None
                    self.agent_holding[agent_id] = combined
                    obj = combined

        # ------------------------------------------------------------------
        # deliver_soup()
        # ------------------------------------------------------------------
        elif name == "deliver_soup":
            action_type = ACT_DELIVER
            held = self.agent_holding.get(agent_id)
            if held:
                obj = held
                self.delivered.append(obj)
                self.agent_holding[agent_id] = None

        # ------------------------------------------------------------------
        # Everything else: check_recipe, wait, [NONE], etc.
        # ------------------------------------------------------------------
        else:
            action_type = ACT_OTHER

        return SymbolicEvent(
            timestamp=ts,
            agent_id=agent_id,
            action_str=raw,
            action_type=action_type,
            obj=obj,
            effects=effects,
            preconditions=preconditions,
        )


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def build_symbolic_trace(
    episode: CollabEpisode,
) -> Tuple[List[SymbolicEvent], List[ObjInstance]]:
    """
    Build a symbolic trace from a CollabEpisode.

    Processes actions from total_action_list in timestamp order, simulating
    object state to track what was held / placed on counter / delivered.

    Returns:
        events    – List[SymbolicEvent] sorted by timestamp
        delivered – List[ObjInstance] that reached the delivery station
                    (used for goal-reaching classification)
    """
    simulator = WorldStateSimulator()
    events: List[SymbolicEvent] = []

    for action in episode.all_actions_sorted():
        event = simulator.process_action(action)
        events.append(event)

    return events, simulator.delivered
