"""
detect_interdependence.py
--------------------------
Detects object-mediated interdependencies in Collab-Overcooked episodes.

Adapted from Upasana et al.'s detect_int algorithm (coop-eval-user-study /
overcookedgym/overcooked-flask/analysis/detect_int_user.py).

Core idea
---------
In Collab-Overcooked, the shared counter is the only handoff space between
agents.  An interdependency occurs when:

  Agent A: place_obj_on_counter()          ← "trigger" (effect)
  Agent B: pickup(X, counter)              ← "acceptance" (uses A's effect)

We classify each detected dependency as:
  constructive     – X contributed to a delivered order; no looping
  looping          – giver re-acquired X after placing, OR receiver held X before
  irrelevant       – X was not used toward any delivery
  non_constructive – match found but none of the above categories apply
                     (rare edge case)

ACCEPTED_DEPENDENCY_WINDOW = 10 timesteps
  A counter pickup is only considered an accepted dependency if it occurs
  within 10 timesteps of the corresponding placement.  This prevents counting
  old, coincidental objects left on the counter.  The threshold was chosen
  relative to Level-1 minimum completion times (~16–23 steps).
  To override, pass `accepted_window=N` to detect_interdependencies().
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from collab_log_to_symbolic import (
    SymbolicEvent,
    ObjInstance,
    ACT_PICKUP_DISPENSER,
    ACT_PICKUP_COUNTER,
    ACT_PICKUP_UTENSIL,
    ACT_PLACE_COUNTER,
    ACT_DELIVER,
)

# Default accepted-dependency window (timesteps)
ACCEPTED_DEPENDENCY_WINDOW = 10


# ---------------------------------------------------------------------------
# Result types
# ---------------------------------------------------------------------------

@dataclass
class InterdependenceEvent:
    """One detected dependency between the two agents."""
    timestep:        int
    receiver_agent:  int
    giver_agent:     int
    obj_id:          str
    obj_type:        str
    giver_action:    str   # the place_obj_on_counter() that created the trigger
    receiver_action: str   # the pickup(X, counter) that accepted it
    giver_timestep:  int
    category:        str   # "constructive" | "looping" | "irrelevant" | "non_constructive"


@dataclass
class InterdependenceResult:
    constructive:           int = 0
    non_constructive:       int = 0   # logically unreachable with current 3-check logic (always 0)
    looping:                int = 0
    irrelevant:             int = 0
    # total counter placements by either agent (triggers, whether accepted or not)
    total_triggered_placements: int = 0
    events: List[InterdependenceEvent] = field(default_factory=list)

    @property
    def total(self) -> int:
        """Total accepted dependencies (those that were picked up within the window)."""
        return self.constructive + self.non_constructive + self.looping + self.irrelevant

    @property
    def interdependence_density(self) -> float:
        """Fraction of accepted dependencies that were constructive."""
        return self.constructive / self.total if self.total else 0.0

    @property
    def accepted_dependency_rate(self) -> float:
        """
        Fraction of all triggered counter placements that were accepted (picked up
        within the window) by the other agent.

        Denominator = total_triggered_placements (all place_obj_on_counter events).
        Numerator   = total accepted (= self.total).
        """
        denom = self.total_triggered_placements
        return self.total / denom if denom else 0.0


# ---------------------------------------------------------------------------
# Helper: build hold timeline
# ---------------------------------------------------------------------------

def _build_hold_timeline(
    events: List[SymbolicEvent],
) -> Dict[str, List[Tuple[int, int]]]:
    """
    Build a complete history of which agent held each object and when.

    Returns {obj_id: [(agent_id, timestamp), ...]} sorted by timestamp.
    Used for loop-detection checks without needing to scan snapshots.
    """
    timeline: Dict[str, List[Tuple[int, int]]] = {}

    for ev in events:
        # Dispenser or utensil pickups → agent gains a new or processed object
        if ev.action_type in (ACT_PICKUP_DISPENSER, ACT_PICKUP_UTENSIL):
            if ev.obj:
                _append(timeline, ev.obj.obj_id, ev.agent_id, ev.timestamp)

        # Counter pickup → agent gains the specific object that was placed there
        elif ev.action_type == ACT_PICKUP_COUNTER:
            picked = ev.preconditions.get("counter")
            if picked:
                _append(timeline, picked.obj_id, ev.agent_id, ev.timestamp)

    return timeline


def _append(
    timeline: Dict[str, List[Tuple[int, int]]],
    obj_id: str,
    agent_id: int,
    ts: int,
) -> None:
    if obj_id not in timeline:
        timeline[obj_id] = []
    timeline[obj_id].append((agent_id, ts))


# ---------------------------------------------------------------------------
# Helper: goal-reaching check
# ---------------------------------------------------------------------------

def _build_goal_ids(delivered: List[ObjInstance]) -> Set[str]:
    """
    Return the set of all obj_ids that contributed to a delivered order,
    including raw ingredient IDs carried in ingredient_ids chains.
    """
    ids: Set[str] = set()
    for obj in delivered:
        ids.add(obj.obj_id)
        ids.update(obj.ingredient_ids)
    return ids


# ---------------------------------------------------------------------------
# Main detection function
# ---------------------------------------------------------------------------

def detect_interdependencies(
    events: List[SymbolicEvent],
    delivered: List[ObjInstance],
    accepted_window: int = ACCEPTED_DEPENDENCY_WINDOW,
) -> InterdependenceResult:
    """
    Detect and classify all object-mediated interdependencies in one episode.

    Parameters
    ----------
    events         : symbolic trace from collab_log_to_symbolic.build_symbolic_trace()
    delivered      : delivered ObjInstances (goal objects) from the same call
    accepted_window: max timestep gap between placement and pickup to count
                     as an accepted dependency (default ACCEPTED_DEPENDENCY_WINDOW=10)

    Returns
    -------
    InterdependenceResult with counts and a list of InterdependenceEvents.
    """
    result = InterdependenceResult()
    goal_ids = _build_goal_ids(delivered)

    # Pre-build full hold timeline for loop detection
    hold_timeline = _build_hold_timeline(events)

    # Per-agent effect lists: records of objects placed on the counter
    # Each entry: (ObjInstance, placed_at_timestamp, giver_action_str)
    effect_list: Dict[int, List[Tuple[ObjInstance, int, str]]] = {0: [], 1: []}

    for ev in events:
        agent_id = ev.agent_id
        other_id = 1 - agent_id

        # ------------------------------------------------------------------
        # Check: is this a counter pickup that accepts the other agent's effect?
        # ------------------------------------------------------------------
        if ev.action_type == ACT_PICKUP_COUNTER:
            picked = ev.preconditions.get("counter")
            if picked:
                matched = _find_in_effect_list(
                    obj_id=picked.obj_id,
                    effect_list=effect_list[other_id],
                    current_ts=ev.timestamp,
                    accepted_window=accepted_window,
                )
                if matched is not None:
                    placed_obj, placed_at, giver_action = matched
                    obj_id = placed_obj.obj_id

                    category = _classify(
                        obj_id=obj_id,
                        placed_obj=placed_obj,
                        goal_ids=goal_ids,
                        giver_id=other_id,
                        receiver_id=agent_id,
                        placed_at=placed_at,
                        pickup_ts=ev.timestamp,
                        hold_timeline=hold_timeline,
                    )

                    result.events.append(InterdependenceEvent(
                        timestep=ev.timestamp,
                        receiver_agent=agent_id,
                        giver_agent=other_id,
                        obj_id=obj_id,
                        obj_type=placed_obj.obj_type,
                        giver_action=giver_action,
                        receiver_action=ev.action_str,
                        giver_timestep=placed_at,
                        category=category,
                    ))

                    if category == "constructive":
                        result.constructive += 1
                    elif category == "looping":
                        result.looping += 1
                    elif category == "irrelevant":
                        result.irrelevant += 1
                    else:
                        result.non_constructive += 1

        # ------------------------------------------------------------------
        # Record: counter placements go into this agent's effect list
        # ------------------------------------------------------------------
        if ev.action_type == ACT_PLACE_COUNTER:
            placed = ev.effects.get("counter")
            if placed:
                effect_list[agent_id].append((placed, ev.timestamp, ev.action_str))
                result.total_triggered_placements += 1

    return result


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _find_in_effect_list(
    obj_id: str,
    effect_list: List[Tuple[ObjInstance, int, str]],
    current_ts: int,
    accepted_window: int,
) -> Optional[Tuple[ObjInstance, int, str]]:
    """
    Find the most-recent effect entry for obj_id within the accepted window.
    Scans in reverse (most-recent first).
    Returns None if no match is found or the match is outside the window.
    """
    for placed_obj, placed_at, giver_action in reversed(effect_list):
        if placed_obj.obj_id == obj_id:
            if current_ts - placed_at <= accepted_window:
                return placed_obj, placed_at, giver_action
            break  # found the object but it is too old → stop searching
    return None


def _classify(
    obj_id: str,
    placed_obj: ObjInstance,
    goal_ids: Set[str],
    giver_id: int,
    receiver_id: int,
    placed_at: int,
    pickup_ts: int,
    hold_timeline: Dict[str, List[Tuple[int, int]]],
) -> str:
    """
    Classify one triggered dependency into a category.

    Three binary checks (adapted from Upasana et al.):
      goal_reaching   – obj_id (or its ingredient lineage) contributed to delivery
      not_giver_loop  – giver never re-acquired obj after placing it
      not_rec_loop    – receiver never held obj before picking it up
    """
    # Goal-reaching: obj_id itself OR any of its raw ingredients was delivered
    goal_reaching = (
        obj_id in goal_ids
        or any(iid in goal_ids for iid in (placed_obj.ingredient_ids or []))
    )

    history = hold_timeline.get(obj_id, [])

    # Giver-loop: giver holds obj_id again after placed_at
    not_giver_loop = not any(
        ag == giver_id and ts > placed_at
        for ag, ts in history
    )

    # Receiver-loop: receiver held obj_id before pickup_ts
    not_rec_loop = not any(
        ag == receiver_id and ts < pickup_ts
        for ag, ts in history
    )

    if goal_reaching and not_giver_loop and not_rec_loop:
        return "constructive"
    if not not_giver_loop or not not_rec_loop:
        return "looping"
    if not goal_reaching:
        return "irrelevant"
    return "non_constructive"
