"""
run_multi_model_experiments.py
-------------------------------
Run Collab-Overcooked experiments across multiple LLMs for comparison.

Supports:
- GPT-4o, GPT-3.5-turbo, GPT-4-turbo (OpenAI)
- Claude-3.5-sonnet, Claude-3-opus (Anthropic - requires API key)
- Open-source models via vLLM (Llama, Mistral, etc.)

Usage:
    python run_multi_model_experiments.py \
        --models gpt-4o claude-3-5-sonnet \
        --tasks boiled_egg baked_bell_pepper_soup \
        --episodes 5 \
        --output_dir ../Collab-Overcooked/src/data
"""

import argparse
import subprocess
import os
import time
from datetime import datetime


# Model configurations
MODEL_CONFIGS = {
    'gpt-4o': {
        'framework': 'openai',
        'param': '--gpt_model gpt-4o'
    },
    'gpt-3.5-turbo': {
        'framework': 'openai',
        'param': '--gpt_model gpt-3.5-turbo'
    },
    'gpt-4-turbo': {
        'framework': 'openai',
        'param': '--gpt_model gpt-4-turbo'
    },
    'claude-3-5-sonnet': {
        'framework': 'anthropic',
        'param': '--gpt_model claude-3-5-sonnet-20241022',
        'note': 'Requires ANTHROPIC_API_KEY environment variable'
    },
    'claude-3-opus': {
        'framework': 'anthropic',
        'param': '--gpt_model claude-3-opus-20240229',
        'note': 'Requires ANTHROPIC_API_KEY environment variable'
    }
}

# Task complexity levels (from your proposal)
TASK_LEVELS = {
    'level_1': [
        'boiled_egg', 'boiled_sweet_potato', 'boiled_mushroom',
        'baked_bell_pepper', 'baked_sweet_potato'
    ],
    'level_2': [
        'boiled_corn_slices', 'boiled_potato_slices', 'boiled_green_bean_slices',
        'baked_potato_slices', 'baked_pumpkin_slices'
    ],
    'level_3': [
        'baked_bell_pepper_soup', 'baked_carrot_soup', 'baked_mushroom_soup',
        'baked_potato_soup', 'baked_pumpkin_soup'
    ]
}


def run_experiment(model, task, episode_num, collab_overcooked_dir):
    """Run a single Collab-Overcooked experiment."""
    
    if model not in MODEL_CONFIGS:
        print(f"  [ERROR] Unknown model: {model}")
        return False
    
    config = MODEL_CONFIGS[model]
    
    # Check API key requirements
    if config['framework'] == 'anthropic':
        if 'ANTHROPIC_API_KEY' not in os.environ:
            print(f"  [ERROR] ANTHROPIC_API_KEY not set for {model}")
            return False
    elif config['framework'] == 'openai':
        if 'OPENAI_API_KEY' not in os.environ:
            key_file = os.path.join(collab_overcooked_dir, 'src', 'openai_key.txt')
            if not os.path.exists(key_file):
                print(f"  [ERROR] OpenAI API key not found")
                return False
    
    # Build command
    cmd = [
        'python', 'main.py',
        '--order', task,
        config['param'].split()[0], config['param'].split()[1],
        '--episode', str(episode_num),
        '--horizon', '200'  # Adjust as needed
    ]
    
    print(f"  Running: {model} | {task} | Episode {episode_num}")
    
    try:
        result = subprocess.run(
            cmd,
            cwd=os.path.join(collab_overcooked_dir, 'src'),
            capture_output=True,
            text=True,
            timeout=600  # 10 minute timeout per episode
        )
        
        if result.returncode == 0:
            print(f"    ✓ Success")
            return True
        else:
            print(f"    ✗ Failed: {result.stderr[:200]}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"    ✗ Timeout (>10 min)")
        return False
    except Exception as e:
        print(f"    ✗ Error: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Run multi-model Collab-Overcooked experiments"
    )
    parser.add_argument(
        '--models',
        nargs='+',
        default=['gpt-4o'],
        choices=list(MODEL_CONFIGS.keys()),
        help='Models to evaluate'
    )
    parser.add_argument(
        '--tasks',
        nargs='+',
        help='Specific tasks to run (default: sample from each level)'
    )
    parser.add_argument(
        '--level',
        choices=['level_1', 'level_2', 'level_3', 'all'],
        default='all',
        help='Task complexity level'
    )
    parser.add_argument(
        '--episodes',
        type=int,
        default=5,
        help='Number of episodes per (model, task) pair'
    )
    parser.add_argument(
        '--collab_dir',
        default='../Collab-Overcooked',
        help='Path to Collab-Overcooked directory'
    )
    
    args = parser.parse_args()
    
    # Determine tasks to run
    if args.tasks:
        tasks = args.tasks
    else:
        if args.level == 'all':
            # Sample 2 tasks from each level
            tasks = (TASK_LEVELS['level_1'][:2] + 
                    TASK_LEVELS['level_2'][:2] + 
                    TASK_LEVELS['level_3'][:2])
        else:
            tasks = TASK_LEVELS[args.level]
    
    print(f"\n{'='*60}")
    print(f"Multi-Model Experiment Runner")
    print(f"{'='*60}")
    print(f"Models: {', '.join(args.models)}")
    print(f"Tasks: {', '.join(tasks)}")
    print(f"Episodes per task: {args.episodes}")
    print(f"Total experiments: {len(args.models) * len(tasks) * args.episodes}")
    print(f"{'='*60}\n")
    
    # Confirm
    response = input("Proceed? (y/n): ")
    if response.lower() != 'y':
        print("Aborted.")
        return
    
    # Run experiments
    start_time = time.time()
    results = []
    
    for model in args.models:
        print(f"\n{'='*60}")
        print(f"Model: {model}")
        print(f"{'='*60}")
        
        if model in MODEL_CONFIGS and 'note' in MODEL_CONFIGS[model]:
            print(f"  Note: {MODEL_CONFIGS[model]['note']}")
        
        for task in tasks:
            print(f"\nTask: {task}")
            
            for episode in range(1, args.episodes + 1):
                success = run_experiment(model, task, episode, args.collab_dir)
                results.append({
                    'model': model,
                    'task': task,
                    'episode': episode,
                    'success': success,
                    'timestamp': datetime.now().isoformat()
                })
                
                # Small delay to avoid rate limits
                time.sleep(2)
    
    # Summary
    elapsed = time.time() - start_time
    successes = sum(1 for r in results if r['success'])
    total = len(results)
    
    print(f"\n{'='*60}")
    print(f"Experiment Summary")
    print(f"{'='*60}")
    print(f"Completed: {successes}/{total} ({100*successes/total:.1f}%)")
    print(f"Time elapsed: {elapsed/60:.1f} minutes")
    print(f"Data saved to: {args.collab_dir}/src/data/")
    print(f"\nNext steps:")
    print(f"1. Run interdependence analysis:")
    print(f"   cd interdependence-overcooked")
    print(f"   python run_analysis.py --log_dir {args.collab_dir}/src/data/ \\")
    print(f"       --output results/multi_model_results.csv")
    print(f"2. Run correlation analysis (see PROJECT_GUIDE.md)")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    main()
