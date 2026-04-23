"""
Heterogeneous Multi-Agent Main Script
Supports different LLM families for Agent 0 and Agent 1
Tracks log probabilities and attention maps per turn
"""

import time
import datetime
import os
import json
from argparse import ArgumentParser
import numpy as np
from rich import print as rprint
import copy

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'  
os.environ["CUDA_VISIBLE_DEVICES"] = "-1" 

from distutils.util import strtobool
import importlib_metadata

VERSION = importlib_metadata.version("overcooked_ai")
cwd = os.getcwd()
PROMPT_DIR = os.path.join(cwd, "prompts")
print(f'\n----Overcooked version: {VERSION}----\n')

from overcooked_ai_py.mdp.overcooked_mdp import OvercookedGridworld
from overcooked_ai_py.mdp.overcooked_env import OvercookedEnv
from overcooked_ai_py.agents.agent import AgentGroup
from overcooked_ai_py.mdp.actions import Action

from collab.heterogeneous_modules import statistics_dict_heterogeneous, turn_statistics_dict_heterogeneous
from collab.web_util import output_to_port, check_port_in_use, change_port
from utils import make_heterogeneous_agent, combine_statistic_dict_heterogeneous

def boolean_argument(value):
    """Convert a string value to boolean."""
    return bool(strtobool(value))

def check_recipe_parse(variant):
    recipe_name_list = os.listdir(PROMPT_DIR+'/recipe/') 
    recipe_filename = ""
    for r in recipe_name_list:
        if variant['order'] in r.lower():
            recipe_filename = r
            break
    if recipe_filename == "":
        raise ValueError("Not valid order name!")
    else:
        return True


def main(variant):
    layout = variant['layout']
    horizon = variant['horizon']
    episode = variant['episode']
    mode = variant['mode']
    
    mdp = OvercookedGridworld.from_layout_name(layout)

    # Set order according to parser
    if variant['order'] != "" and check_recipe_parse(variant):
        mdp.start_order_list = [variant['order']]
        mdp.one_task_mode = True

    env = OvercookedEnv(mdp, horizon=horizon)
    env.reset()

    # Different models for each agent
    p0_model = variant['p0_model']
    p1_model = variant['p1_model']
    print(f"\n=== Agent 0: {p0_model} | Agent 1: {p1_model} ===\n")

    start_time = time.time()
    results = []

    actor_list = ['chef', 'assistant']
    
    for i in range(episode):  
        agents_list = []
        current_time = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        
        # Create save directory with both model names
        save_dir = f"{args.statistics_save_dir}/{p0_model}_vs_{p1_model}/{args.order}"
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
        
        filename = f"{save_dir}/experiment_{current_time}_{args.order}.json"

        # Create heterogeneous agents
        for agent_idx, (model_name, actor) in enumerate([(p0_model, actor_list[0]), (p1_model, actor_list[1])]):
            agent = make_heterogeneous_agent(
                mdp=mdp,
                layout=layout,
                model=model_name,
                model_dirname=variant['model_dirname'],
                local_server_api=variant['local_server_api'],
                retrival_method=variant['retrival_method'],
                K=variant['K'],
                actor=actor,
                agent_index=agent_idx,
                track_probabilities=True,  # Enable probability tracking
                track_attention=True        # Enable attention tracking
            )
            agents_list.append(agent)

        team = AgentGroup(*agents_list)
        team.reset()

        env.reset()
        r_total = 0

        if mode == 'exp':
            for t in range(horizon):
                s_t = env.state
                print(f'\n>>>>>>>>>>>>>time: {t}<<<<<<<<<<<<<<<<<<<<<\n')
                map_str = env.mdp.state_string(s_t).replace('ø', 'o')
                print(map_str)   
                
                a_t, ingredient_for_pickup = team.joint_action(s_t) 
                print(a_t)
                dialogue_t = team.reset_dialogue()
                print(f"\n-----------Controller-----------\n")    
                print(f"action: P0 {Action.to_char(a_t[0])} | P1 {Action.to_char(a_t[1])}")
                parm = ingredient_for_pickup

                obs, reward, done, env_info = env.step(a_t, parm)

                ml_actions = obs.ml_actions
                skills = f""
                for i, ml_action in enumerate(ml_actions):
                    if ml_action == None:
                        continue
                    skills += f"P{i} finished <{ml_action}>. "
                print(skills)

                r_total += reward
                if reward > 0:
                    statistics_dict_heterogeneous['total_order_finished'].append(s_t.current_k_order[0])
                    team.agents[1].teammate_ml_actions.append({'timestamp': t, 'action': "deliver_soup()"})
                
                rprint("[red]" + f'r: {reward} | total: {r_total}\n\n')
                print(f"P0's real behavior: {team.agents[1].teammate_ml_actions}")
                print(f"P1's real behavior: {team.agents[0].teammate_ml_actions}")

                # Save statistics with probability and attention data
                turn_statistics_dict_agent0 = team.agents[0].turn_statistics_dict
                turn_statistics_dict_agent1 = team.agents[1].turn_statistics_dict

                turn_statistics_dict_both = combine_statistic_dict_heterogeneous(
                    turn_statistics_dict_agent0,
                    turn_statistics_dict_agent1,
                    map_str,
                    reward
                )

                statistics_dict_heterogeneous['total_timestamp'].append(t)
                statistics_dict_heterogeneous['total_score'] = r_total
                statistics_dict_heterogeneous['total_action_list'][0] = team.agents[1].teammate_ml_actions
                statistics_dict_heterogeneous['total_action_list'][1] = team.agents[0].teammate_ml_actions
                statistics_dict_heterogeneous['content'].append(turn_statistics_dict_both)
                
                # Add model information
                statistics_dict_heterogeneous['agent_models'] = {
                    'agent_0': p0_model,
                    'agent_1': p1_model
                }
                
                with open(filename, 'w') as f:
                    json.dump(statistics_dict_heterogeneous, f, indent=4)
                
                if variant['test_mode'] == 'fix_task':
                    if reward != 0:
                        print("Task succeeded!")
                        break
        
        print(f"Episode {i+1}/{episode}: {r_total}\n====\n\n")
        results.append(r_total)
   
    end_time = time.time()
    print(f"Cost time: {end_time - start_time:.3f}s-----\n\n")
    return results


if __name__ == '__main__':
    parser = ArgumentParser(description='Heterogeneous OvercookedAI Experiment')

    # Environment settings
    parser.add_argument('--layout', '-l', type=str, default='new_env', choices=['new_env'])
    parser.add_argument('--horizon', type=int, default=120, help='Horizon steps in one game')
    parser.add_argument('--episode', type=int, default=1, help='Number of episodes')

    # Model settings - separate for each agent
    parser.add_argument('--p0_model', type=str, required=True, 
                       help='Model for Agent 0 (Chef): Qwen2.5-7B-Instruct, gemma-2-9b-it, Meta-Llama-3.1-8B-Instruct')
    parser.add_argument('--p1_model', type=str, required=True,
                       help='Model for Agent 1 (Assistant): Qwen2.5-7B-Instruct, gemma-2-9b-it, Meta-Llama-3.1-8B-Instruct')
    
    parser.add_argument('--retrival_method', type=str, default="recent_k", 
                       choices=['recent_k', 'bert_topk'])
    parser.add_argument('--K', type=int, default=0, help="Number of dialogues to retrieve")

    # Open-source model settings
    parser.add_argument('--model_dirname', type=str, default='.', 
                       help='Base directory of open-source models')      
    parser.add_argument('--local_server_api', type=str, default="http://localhost:8000/v1", 
                       help='IP and port address for vLLM server')     
    
    # Execution settings
    parser.add_argument('--mode', type=str, default='exp', 
                       choices=['exp', 'debug_validator', 'develop'])                                
    parser.add_argument('--test_mode', type=str, default='fix_task', 
                       choices=['fix_task', 'fix_time'])
    parser.add_argument('--order', type=str, default="", help='Task order name')
    parser.add_argument('--statistics_save_dir', type=str, default='heterogeneous_data', 
                       help='Save directory for statistics')

    args = parser.parse_args()
    variant = vars(args)

    start_time = time.time()
    results = main(variant)
    end_time = time.time()
    
    print(f"\n=======Finished all episodes=========\n")
    print(f"Results: {results}")
    print(f"Mean score: {np.mean(results):.2f} ± {np.std(results):.2f}")
    print(f"Total time: {end_time - start_time:.3f}s\n")
