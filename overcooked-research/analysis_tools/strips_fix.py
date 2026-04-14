"""
Quick fix script to demonstrate corrected STRIPS execution.
Run this to see the solo and collaborative plans work correctly.
"""

from dataclasses import dataclass, field
from typing import Set, Tuple
from copy import deepcopy


@dataclass
class Predicate:
    """A single predicate in STRIPS representation."""
    name: str
    args: Tuple[str, ...]
    
    def __str__(self):
        return f"{self.name}({', '.join(self.args)})"
    
    def __hash__(self):
        return hash((self.name, self.args))
    
    def __eq__(self, other):
        return self.name == other.name and self.args == other.args


@dataclass
class State:
    """A STRIPS state - set of true predicates."""
    predicates: Set[Predicate] = field(default_factory=set)
    
    def holds(self, predicate: Predicate) -> bool:
        return predicate in self.predicates
    
    def add(self, predicate: Predicate):
        self.predicates.add(predicate)
    
    def remove(self, predicate: Predicate):
        self.predicates.discard(predicate)


@dataclass
class Action:
    """A STRIPS action with preconditions and effects."""
    name: str
    parameters: dict
    preconditions: Set[Predicate]
    add_effects: Set[Predicate]
    delete_effects: Set[Predicate]
    
    def is_applicable(self, state: State) -> bool:
        return all(state.holds(p) for p in self.preconditions)
    
    def apply(self, state: State) -> State:
        if not self.is_applicable(state):
            raise ValueError(f"Action {self.name} not applicable")
        
        new_state = State(state.predicates.copy())
        for pred in self.delete_effects:
            new_state.remove(pred)
        for pred in self.add_effects:
            new_state.add(pred)
        return new_state


# Helper functions
def holding(agent: str, obj: str) -> Predicate:
    return Predicate("holding", (agent, obj))

def on_counter(obj: str) -> Predicate:
    return Predicate("on_counter", (obj,))

def in_utensil(obj: str, utensil: str) -> Predicate:
    return Predicate("in_utensil", (obj, utensil))

def cooked(obj: str) -> Predicate:
    return Predicate("cooked", (obj,))

def in_dish(obj: str, dish: str) -> Predicate:
    return Predicate("in_dish", (obj, dish))

def delivered(dish: str) -> Predicate:
    return Predicate("delivered", (dish,))

def empty_hand(agent: str) -> Predicate:
    return Predicate("empty_hand", (agent,))

def utensil_empty(utensil: str) -> Predicate:
    return Predicate("utensil_empty", (utensil,))

def utensil_ready(utensil: str, obj: str) -> Predicate:
    return Predicate("utensil_ready", (utensil, obj))


class OvercookedActions:
    """Factory for creating Overcooked STRIPS actions."""
    
    @staticmethod
    def pickup_ingredient(agent: str, ingredient: str) -> Action:
        """Pick up a raw ingredient (simplified - no location required)."""
        return Action(
            name="pickup_ingredient",
            parameters={"agent": agent, "ingredient": ingredient},
            preconditions={
                empty_hand(agent)
            },
            add_effects={
                holding(agent, ingredient)
            },
            delete_effects={
                empty_hand(agent)
            }
        )
    
    @staticmethod
    def place_on_counter(agent: str, obj: str) -> Action:
        """Place held object on the shared counter."""
        return Action(
            name="place_on_counter",
            parameters={"agent": agent, "object": obj},
            preconditions={
                holding(agent, obj)
            },
            add_effects={
                on_counter(obj),
                empty_hand(agent)
            },
            delete_effects={
                holding(agent, obj)
            }
        )
    
    @staticmethod
    def pickup_from_counter(agent: str, obj: str) -> Action:
        """Pick up object from the shared counter."""
        return Action(
            name="pickup_from_counter",
            parameters={"agent": agent, "object": obj},
            preconditions={
                on_counter(obj),
                empty_hand(agent)
            },
            add_effects={
                holding(agent, obj)
            },
            delete_effects={
                on_counter(obj),
                empty_hand(agent)
            }
        )
    
    @staticmethod
    def place_in_utensil(agent: str, obj: str, utensil: str) -> Action:
        """Place object in a utensil (pot, oven, cutting board)."""
        return Action(
            name="place_in_utensil",
            parameters={"agent": agent, "object": obj, "utensil": utensil},
            preconditions={
                holding(agent, obj),
                utensil_empty(utensil)
            },
            add_effects={
                in_utensil(obj, utensil),
                empty_hand(agent)
            },
            delete_effects={
                holding(agent, obj),
                utensil_empty(utensil)
            }
        )
    
    @staticmethod
    def wait_and_cook(obj: str, utensil: str) -> Action:
        """Wait for utensil to cook object."""
        return Action(
            name="wait_and_cook",
            parameters={"object": obj, "utensil": utensil},
            preconditions={
                in_utensil(obj, utensil)
            },
            add_effects={
                cooked(obj),
                utensil_ready(utensil, obj)
            },
            delete_effects=set()
        )
    
    @staticmethod
    def pickup_from_utensil(agent: str, obj: str, utensil: str) -> Action:
        """Pick up processed object from utensil."""
        return Action(
            name="pickup_from_utensil",
            parameters={"agent": agent, "object": obj, "utensil": utensil},
            preconditions={
                utensil_ready(utensil, obj),
                empty_hand(agent)
            },
            add_effects={
                holding(agent, obj),
                utensil_empty(utensil)
            },
            delete_effects={
                in_utensil(obj, utensil),
                utensil_ready(utensil, obj),
                empty_hand(agent)
            }
        )
    
    @staticmethod
    def fill_dish(agent: str, obj: str, dish: str) -> Action:
        """Put processed object into dish and hold it."""
        return Action(
            name="fill_dish",
            parameters={"agent": agent, "object": obj, "dish": dish},
            preconditions={
                holding(agent, obj)
            },
            add_effects={
                in_dish(obj, dish),
                holding(agent, dish)
            },
            delete_effects={
                holding(agent, obj)
            }
        )
    
    @staticmethod
    def deliver_dish(agent: str, dish: str) -> Action:
        """Deliver completed dish."""
        return Action(
            name="deliver_dish",
            parameters={"agent": agent, "dish": dish},
            preconditions={
                holding(agent, dish)
            },
            add_effects={
                delivered(dish),
                empty_hand(agent)
            },
            delete_effects={
                holding(agent, dish)
            }
        )


def create_initial_state() -> State:
    """Create initial state for boiled egg task."""
    state = State()
    state.add(empty_hand("agent_0"))
    state.add(empty_hand("agent_1"))
    state.add(utensil_empty("pot"))
    return state


def execute_solo_plan():
    """Execute a solo plan where agent_0 does everything."""
    state = create_initial_state()
    
    plan = [
        ("Step 1", "agent_0", OvercookedActions.pickup_ingredient("agent_0", "egg_1")),
        ("Step 2", "agent_0", OvercookedActions.place_in_utensil("agent_0", "egg_1", "pot")),
        ("Step 3", "system", OvercookedActions.wait_and_cook("egg_1", "pot")),
        ("Step 4", "agent_0", OvercookedActions.pickup_from_utensil("agent_0", "egg_1", "pot")),
        ("Step 5", "agent_0", OvercookedActions.fill_dish("agent_0", "egg_1", "dish_1")),
        ("Step 6", "agent_0", OvercookedActions.deliver_dish("agent_0", "dish_1"))
    ]
    
    print("=" * 70)
    print("SOLO PLAN: Agent 0 does everything")
    print("=" * 70)
    print(f"\nInitial State ({len(state.predicates)} predicates):")
    for pred in sorted(state.predicates, key=str):
        print(f"  {pred}")
    
    success_count = 0
    
    for step_name, agent, action in plan:
        print(f"\n{step_name} [{agent:8s}]: {action.name}")
        
        if action.is_applicable(state):
            state = action.apply(state)
            success_count += 1
            print("  ✓ Applied successfully")
        else:
            missing = [p for p in action.preconditions if not state.holds(p)]
            print(f"  ✗ FAILED - Missing: {missing}")
            break
    
    print("\n" + "=" * 70)
    print(f"Execution: {success_count}/{len(plan)} steps completed")
    print("Counter Handoffs: 0 (solo work)")
    print("Constructive Interdependencies: 0")
    print("=" * 70)
    
    return state


def execute_collaborative_plan():
    """Execute a collaborative plan with counter handoff."""
    state = create_initial_state()
    
    plan = [
        # Agent 0: Cook
        ("Step 1", "agent_0", OvercookedActions.pickup_ingredient("agent_0", "egg_1")),
        ("Step 2", "agent_0", OvercookedActions.place_in_utensil("agent_0", "egg_1", "pot")),
        ("Step 3", "system", OvercookedActions.wait_and_cook("egg_1", "pot")),
        ("Step 4", "agent_0", OvercookedActions.pickup_from_utensil("agent_0", "egg_1", "pot")),
        
        # INTERDEPENDENCE: Agent 0 places on counter
        ("Step 5", "agent_0", OvercookedActions.place_on_counter("agent_0", "egg_1")),
        
        # Agent 1: Deliver
        ("Step 6", "agent_1", OvercookedActions.pickup_from_counter("agent_1", "egg_1")),
        ("Step 7", "agent_1", OvercookedActions.fill_dish("agent_1", "egg_1", "dish_1")),
        ("Step 8", "agent_1", OvercookedActions.deliver_dish("agent_1", "dish_1"))
    ]
    
    print("\n" + "=" * 70)
    print("COLLABORATIVE PLAN: Agents share work via counter handoff")
    print("=" * 70)
    print(f"\nInitial State ({len(state.predicates)} predicates):")
    for pred in sorted(state.predicates, key=str):
        print(f"  {pred}")
    
    success_count = 0
    interdependencies = 0
    
    for step_name, agent, action in plan:
        print(f"\n{step_name} [{agent:8s}]: {action.name}")
        
        if action.is_applicable(state):
            state = action.apply(state)
            success_count += 1
            print("  ✓ Applied successfully")
            
            if action.name == "place_on_counter":
                print("  🔗 TRIGGER: Counter handoff initiated")
            elif action.name == "pickup_from_counter":
                print("  🤝 INTERDEPENDENCE DETECTED!")
                interdependencies += 1
        else:
            missing = [p for p in action.preconditions if not state.holds(p)]
            print(f"  ✗ FAILED - Missing: {missing}")
            break
    
    print("\n" + "=" * 70)
    print(f"Execution: {success_count}/{len(plan)} steps completed")
    print(f"Counter Handoffs (Triggers): 1")
    print(f"Constructive Interdependencies (Accepted): {interdependencies}")
    print(f"CI Density: {interdependencies}/{interdependencies} = 1.0")
    print(f"Acceptance Rate: {interdependencies}/1 = 1.0")
    print("=" * 70)
    
    return state


if __name__ == "__main__":
    print("\n🎯 STRIPS Representation Demo - Corrected Version")
    print("=" * 70)
    
    # Execute solo plan
    final_state_solo = execute_solo_plan()
    
    # Check if goal achieved
    if delivered("dish_1") in final_state_solo.predicates:
        print("\n✅ SOLO PLAN: Goal achieved!")
    else:
        print("\n❌ SOLO PLAN: Goal NOT achieved")
    
    # Execute collaborative plan
    final_state_collab = execute_collaborative_plan()
    
    # Check if goal achieved
    if delivered("dish_1") in final_state_collab.predicates:
        print("\n✅ COLLABORATIVE PLAN: Goal achieved!")
    else:
        print("\n❌ COLLABORATIVE PLAN: Goal NOT achieved")
    
    print("\n" + "=" * 70)
    print("KEY INSIGHT:")
    print("Both plans achieve the goal, but collaborative plan has CI=1")
    print("This demonstrates: High task success can occur with OR without")
    print("genuine collaboration (interdependence)!")
    print("=" * 70)
