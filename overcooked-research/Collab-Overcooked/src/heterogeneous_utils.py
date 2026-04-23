"""
Utility functions for heterogeneous agent experiments
"""

import copy
from collab.heterogeneous_modules import HeterogeneousModule, turn_statistics_dict_heterogeneous
from collab.collab import LLMAgents
from overcooked_ai_py.mdp.overcooked_mdp import OvercookedGridworld
from overcooked_ai_py.planning.planners import MediumLevelActionManager


def make_heterogeneous_agent(
    mdp: OvercookedGridworld,
    layout: str,
    model: str,
    model_dirname: str = ".",
    local_server_api: str = "http://localhost:8000/v1",
    retrival_method: str = "recent_k",
    K: int = 0,
    actor: str = "chef",
    agent_index: int = 0,
    track_probabilities: bool = True,
    track_attention: bool = True,
):
    """
    Create a heterogeneous LLM agent with probability and attention tracking.
    
    Args:
        mdp: Overcooked MDP
        layout: Layout name
        model: Model name (e.g., "Qwen2.5-7B-Instruct", "gemma-2-9b-it", "Meta-Llama-3.1-8B-Instruct")
        model_dirname: Base directory containing models
        local_server_api: vLLM server API endpoint
        retrival_method: Retrieval method for history
        K: Number of history items to retrieve
        actor: "chef" or "assistant"
        agent_index: 0 or 1
        track_probabilities: Whether to track log probabilities
        track_attention: Whether to track attention weights
    
    Returns:
        HeterogeneousLLMAgent instance
    """
    mlam = MediumLevelActionManager(mdp, None)
    
    # Create heterogeneous agent (extends LLMAgents)
    agent = HeterogeneousLLMAgent(
        mlam=mlam,
        layout=layout,
        model=model,
        model_dirname=model_dirname,
        local_server_api=local_server_api,
        retrival_method=retrival_method,
        K=K,
        actor=actor,
        agent_index=agent_index,
        track_probabilities=track_probabilities,
        track_attention=track_attention,
    )
    
    agent.set_agent_index(agent_index)
    
    return agent


class HeterogeneousLLMAgent(LLMAgents):
    """
    Extended LLMAgent with heterogeneous model support and tracking capabilities.
    """
    
    def __init__(
        self,
        mlam,
        layout,
        model="Qwen2.5-7B-Instruct",
        model_dirname="~/",
        local_server_api="http://localhost:8000/v1",
        retrival_method="recent_k",
        K=1,
        actor="",
        auto_unstuck=False,
        controller_mode="new",
        debug_mode="N",
        agent_index=None,
        outdir=None,
        track_probabilities=True,
        track_attention=True,
    ):
        # Call parent constructor
        super().__init__(
            mlam=mlam,
            layout=layout,
            model=model,
            model_dirname=model_dirname,
            local_server_api=local_server_api,
            retrival_method=retrival_method,
            K=K,
            actor=actor,
            auto_unstuck=auto_unstuck,
            controller_mode=controller_mode,
            debug_mode=debug_mode,
            agent_index=agent_index,
            outdir=outdir,
        )
        
        self.track_probabilities = track_probabilities
        self.track_attention = track_attention
        
        # Use heterogeneous module instead of base Module
        turn_statistics_dict_cp = copy.deepcopy(turn_statistics_dict_heterogeneous)
        self.turn_statistics_dict = turn_statistics_dict_cp
    
    def create_gptmodule(self, module_name, file_type="txt", retrival_method="recent_k", K=10):
        """
        Create heterogeneous module instead of standard Module.
        """
        print(f"\n--->Initializing Heterogeneous {module_name} for {self.model}<---\n")

        model_name = "gpt"
        if module_name == "planner":
            prompt_file = os.path.join(
                self.prompt_root if hasattr(self, 'prompt_root') else PROMPT_DIR,
                "gpt",
                f"{self.actor}_{self.communication_role}.{file_type}",
            )
            self.prompt_file = prompt_file
        else:
            raise Exception(f"Module {module_name} not supported.")
        
        self.prompt_root = "/".join(self.prompt_file.split("/")[:-1])
        messages = [{"role": "system", "content": ""}]

        return HeterogeneousModule(
            messages,
            self.model,
            self.model_dirname,
            self.local_server_api,
            retrival_method,
            K,
            track_probabilities=self.track_probabilities,
            track_attention=self.track_attention,
        )
    
    def generate_ml_action(self, state):
        """
        Override to capture generation details.
        """
        # Call parent method
        ml_action = super().generate_ml_action(state)
        
        # If planner has generation details, save them
        if hasattr(self.planner, 'last_generation_details'):
            generation_details = self.planner.last_generation_details
            
            # Add to turn statistics
            if generation_details:
                self.turn_statistics_dict["content"]["generation_details"][self.agent_index].append({
                    "timestamp": self.current_timestep,
                    "action": ml_action,
                    "log_probs": generation_details.get("log_probs", []),
                    "attention_weights": generation_details.get("attention_weights", None),
                    "finish_reason": generation_details.get("finish_reason", "unknown"),
                })
        
        return ml_action


def combine_statistic_dict_heterogeneous(dict_agent0, dict_agent1, map_str, reward):
    """
    Combine statistics from both heterogeneous agents including generation details.
    """
    combined_dict = copy.deepcopy(turn_statistics_dict_heterogeneous)
    
    # Copy basic statistics
    combined_dict["timestamp"] = dict_agent0["timestamp"]
    combined_dict["order_list"] = dict_agent0["order_list"]
    combined_dict["actions"] = dict_agent0["actions"] + dict_agent1["actions"]
    combined_dict["map"] = map_str
    combined_dict["statistical_data"]["score"] = reward
    
    # Merge communication data (including log_probs and attention)
    for i in range(2):
        agent_dict = dict_agent0 if i == 0 else dict_agent1
        combined_dict["statistical_data"]["communication"][i] = agent_dict["statistical_data"]["communication"][i]
        combined_dict["statistical_data"]["error"][i] = agent_dict["statistical_data"]["error"][i]
        combined_dict["statistical_data"]["error_correction"][i] = agent_dict["statistical_data"]["error_correction"][i]
    
    # Merge content (including generation_details)
    for i in range(2):
        agent_dict = dict_agent0 if i == 0 else dict_agent1
        combined_dict["content"]["observation"][i] = agent_dict["content"]["observation"][i]
        combined_dict["content"]["reflection"][i] = agent_dict["content"]["reflection"][i]
        combined_dict["content"]["content"][i] = agent_dict["content"]["content"][i]
        combined_dict["content"]["action_list"][i] = agent_dict["content"]["action_list"][i]
        combined_dict["content"]["generation_details"][i] = agent_dict["content"]["generation_details"][i]
    
    return combined_dict


# Import this at the end to avoid circular imports
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
PROMPT_DIR = os.path.join(os.getcwd(), "prompts")
