"""
collab_log_parser.py
--------------------
Parses Collab-Overcooked experiment JSON logs into CollabEpisode objects.

Log format expected (from Collab-Overcooked/src/collab/modules.py):
{
  "total_timestamp": [0, 1, ...],
  "total_order_finished": ["boiled_egg"],   # empty list if failed
  "total_score": 20,
  "total_action_list": [
      [{"timestamp": int, "action": str}, ...],  # agent 0
      [{"timestamp": int, "action": str}, ...]   # agent 1
  ],
  "content": [...]  # per-timestep records (optional for interdependence analysis)
}
"""

import json
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any


@dataclass
class AgentAction:
    """A single completed high-level action from an agent's total_action_list."""
    timestamp: int
    action: str
    agent_id: int


@dataclass
class CollabEpisode:
    """
    Parsed representation of one Collab-Overcooked experiment run.
    Wraps the top-level statistics_dict JSON structure.
    """
    total_score: int
    total_orders_finished: List[str]
    total_timestamps: List[int]
    agent0_actions: List[AgentAction]
    agent1_actions: List[AgentAction]
    content: List[Dict] = field(default_factory=list)

    @classmethod
    def from_json(cls, path: str) -> "CollabEpisode":
        """Load and parse an experiment JSON file."""
        with open(path) as f:
            data = json.load(f)

        agent0_actions = [
            AgentAction(timestamp=a["timestamp"], action=a["action"], agent_id=0)
            for a in data.get("total_action_list", [[], []])[0]
        ]
        agent1_actions = [
            AgentAction(timestamp=a["timestamp"], action=a["action"], agent_id=1)
            for a in data.get("total_action_list", [[], []])[1]
        ]

        return cls(
            total_score=data.get("total_score", 0),
            total_orders_finished=data.get("total_order_finished", []),
            total_timestamps=data.get("total_timestamp", []),
            agent0_actions=agent0_actions,
            agent1_actions=agent1_actions,
            content=data.get("content", []),
        )

    @property
    def succeeded(self) -> bool:
        return len(self.total_orders_finished) > 0

    def all_actions_sorted(self) -> List[AgentAction]:
        """Return all agent actions merged and sorted by timestamp.
        Ties broken by agent_id (agent 0 first).
        """
        all_actions = self.agent0_actions + self.agent1_actions
        return sorted(all_actions, key=lambda a: (a.timestamp, a.agent_id))
