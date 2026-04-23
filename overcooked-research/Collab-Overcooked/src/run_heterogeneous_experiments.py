"""
Run Heterogeneous LLM Experiments
Executes all model combinations from the experimental matrix
"""

import subprocess
import itertools
import os
import json
import pandas as pd
from datetime import datetime
from typing import List, Dict
import argparse


# Model definitions (adjust paths as needed)
MODELS = {
    "Qwen": "Qwen/Qwen2.5-7B-Instruct",
    "Gemma": "google/gemma-2-9b-it",
    "Llama": "meta-llama/Meta-Llama-3.1-8B-Instruct",
}

# Task complexity levels
LEVEL_1_TASKS = [
    "boiled_egg",
    "boiled_sweet_potato",
    "baked_bell_pepper",
    "boiled_mushroom",
    "baked_sweet_potato"
]

LEVEL_2_TASKS = [
    "boiled_corn_slices",
    "boiled_potato_slices",
    "baked_potato_slices",
    "boiled_green_bean_slices",
    "baked_pumpkin_slices"
]

LEVEL_3_TASKS = [
    "baked_bell_pepper_soup",
    "baked_carrot_soup",
    "baked_mushroom_soup",
    "baked_potato_soup",
    "baked_pumpkin_soup"
]


def run_single_experiment(
    p0_model: str,
    p1_model: str,
    task: str,
    episodes: int,
    model_dirname: str,
    server_api: str,
    horizon: int = 120,
) -> Dict:
    """
    Run a single heterogeneous experiment.
    
    Args:
        p0_model: Model name for Agent 0 (Chef)
        p1_model: Model name for Agent 1 (Assistant)
        task: Task name
        episodes: Number of episodes
        model_dirname: Base directory for models
        server_api: vLLM server API endpoint
        horizon: Episode horizon
    
    Returns:
        Dictionary with experiment results
    """
    print(f"\n{'='*80}")
    print(f"Running: {p0_model} (Chef) vs {p1_model} (Assistant) on {task}")
    print(f"{'='*80}\n")
    
    cmd = [
        "python", "heterogeneous_main.py",
        "--p0_model", p0_model,
        "--p1_model", p1_model,
        "--order", task,
        "--episode", str(episodes),
        "--horizon", str(horizon),
        "--model_dirname", model_dirname,
        "--local_server_api", server_api,
        "--mode", "exp",
        "--test_mode", "fix_task",
    ]
    
    start_time = datetime.now()
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=3600,  # 1 hour timeout per experiment
        )
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Parse results from stdout
        success = result.returncode == 0
        
        return {
            "p0_model": p0_model,
            "p1_model": p1_model,
            "task": task,
            "episodes": episodes,
            "success": success,
            "duration_seconds": duration,
            "stdout": result.stdout[-500:] if len(result.stdout) > 500 else result.stdout,  # Last 500 chars
            "stderr": result.stderr[-500:] if len(result.stderr) > 500 else result.stderr,
        }
        
    except subprocess.TimeoutExpired:
        return {
            "p0_model": p0_model,
            "p1_model": p1_model,
            "task": task,
            "episodes": episodes,
            "success": False,
            "duration_seconds": 3600,
            "error": "Timeout (1 hour exceeded)",
        }
    except Exception as e:
        return {
            "p0_model": p0_model,
            "p1_model": p1_model,
            "task": task,
            "episodes": episodes,
            "success": False,
            "error": str(e),
        }


def run_level_experiments(
    level: int,
    model_names: List[str],
    episodes_per_task: int,
    model_dirname: str,
    server_api: str,
    results_dir: str,
):
    """
    Run all experiments for a given level.
    
    Args:
        level: 1, 2, or 3
        model_names: List of model names (e.g., ["Qwen", "Gemma", "Llama"])
        episodes_per_task: Number of episodes per task
        model_dirname: Base directory for models
        server_api: vLLM server API endpoint
        results_dir: Directory to save results
    """
    # Select tasks based on level
    if level == 1:
        tasks = LEVEL_1_TASKS
    elif level == 2:
        tasks = LEVEL_2_TASKS
    elif level == 3:
        tasks = LEVEL_3_TASKS
    else:
        raise ValueError(f"Invalid level: {level}")
    
    # Generate all model combinations (including same-model pairs)
    model_combinations = list(itertools.product(model_names, repeat=2))
    
    print(f"\n{'='*80}")
    print(f"Level {level} Experiments")
    print(f"Tasks: {len(tasks)}")
    print(f"Model combinations: {len(model_combinations)}")
    print(f"Episodes per task: {episodes_per_task}")
    print(f"Total experiments: {len(tasks) * len(model_combinations)}")
    print(f"{'='*80}\n")
    
    results = []
    
    for task_idx, task in enumerate(tasks):
        print(f"\nTask {task_idx+1}/{len(tasks)}: {task}")
        
        for combo_idx, (model0_name, model1_name) in enumerate(model_combinations):
            print(f"  Combination {combo_idx+1}/{len(model_combinations)}: {model0_name} vs {model1_name}")
            
            # Get full model paths
            model0_path = MODELS[model0_name]
            model1_path = MODELS[model1_name]
            
            # Run experiment
            result = run_single_experiment(
                p0_model=model0_path,
                p1_model=model1_path,
                task=task,
                episodes=episodes_per_task,
                model_dirname=model_dirname,
                server_api=server_api,
            )
            
            # Add level info
            result["level"] = level
            result["model0_name"] = model0_name
            result["model1_name"] = model1_name
            
            results.append(result)
            
            # Save intermediate results
            df = pd.DataFrame(results)
            csv_path = os.path.join(results_dir, f"level{level}_results_intermediate.csv")
            df.to_csv(csv_path, index=False)
            print(f"    Status: {'✓ Success' if result['success'] else '✗ Failed'}")
            print(f"    Duration: {result['duration_seconds']:.1f}s")
    
    # Save final results
    df = pd.DataFrame(results)
    csv_path = os.path.join(results_dir, f"level{level}_results_final.csv")
    df.to_csv(csv_path, index=False)
    
    # Generate summary
    print(f"\n{'='*80}")
    print(f"Level {level} Summary")
    print(f"{'='*80}")
    print(f"Total experiments: {len(results)}")
    print(f"Successful: {sum(r['success'] for r in results)}")
    print(f"Failed: {sum(not r['success'] for r in results)}")
    print(f"Total time: {sum(r.get('duration_seconds', 0) for r in results)/3600:.2f} hours")
    print(f"\nResults saved to: {csv_path}")
    
    return results


def analyze_results(results_dir: str):
    """
    Analyze and summarize experiment results.
    """
    # Load all results
    all_results = []
    for level in [1, 2, 3]:
        csv_path = os.path.join(results_dir, f"level{level}_results_final.csv")
        if os.path.exists(csv_path):
            df = pd.read_csv(csv_path)
            all_results.append(df)
    
    if not all_results:
        print("No results found!")
        return
    
    df_all = pd.concat(all_results, ignore_index=True)
    
    print(f"\n{'='*80}")
    print("Overall Experiment Summary")
    print(f"{'='*80}\n")
    
    # Success rate by level
    print("Success Rate by Level:")
    for level in [1, 2, 3]:
        level_df = df_all[df_all['level'] == level]
        if len(level_df) > 0:
            success_rate = level_df['success'].mean() * 100
            print(f"  Level {level}: {success_rate:.1f}% ({level_df['success'].sum()}/{len(level_df)})")
    
    # Success rate by model combination
    print("\nSuccess Rate by Model Combination:")
    combo_summary = df_all.groupby(['model0_name', 'model1_name'])['success'].agg(['mean', 'count'])
    combo_summary['mean'] *= 100
    combo_summary = combo_summary.sort_values('mean', ascending=False)
    print(combo_summary.to_string())
    
    # Average duration by level
    print("\nAverage Duration by Level:")
    for level in [1, 2, 3]:
        level_df = df_all[df_all['level'] == level]
        if len(level_df) > 0:
            avg_duration = level_df['duration_seconds'].mean()
            print(f"  Level {level}: {avg_duration:.1f}s ({avg_duration/60:.1f}min)")
    
    # Save summary
    summary_path = os.path.join(results_dir, "experiment_summary.txt")
    with open(summary_path, 'w') as f:
        f.write("="*80 + "\n")
        f.write("Heterogeneous LLM Experiment Summary\n")
        f.write("="*80 + "\n\n")
        f.write(f"Total experiments: {len(df_all)}\n")
        f.write(f"Successful: {df_all['success'].sum()}\n")
        f.write(f"Failed: {(~df_all['success']).sum()}\n")
        f.write(f"Overall success rate: {df_all['success'].mean()*100:.1f}%\n")
        f.write(f"\n{combo_summary.to_string()}\n")
    
    print(f"\nSummary saved to: {summary_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run heterogeneous LLM experiments")
    
    parser.add_argument("--level", type=str, default="all", 
                       choices=["1", "2", "3", "all"],
                       help="Which level(s) to run (default: all)")
    parser.add_argument("--episodes", type=int, default=5,
                       help="Episodes per task (default: 5)")
    parser.add_argument("--model_dirname", type=str, default="/path/to/models",
                       help="Base directory containing models")
    parser.add_argument("--server_api", type=str, default="http://localhost:8000/v1",
                       help="vLLM server API endpoint")
    parser.add_argument("--results_dir", type=str, default="heterogeneous_results",
                       help="Directory to save results")
    parser.add_argument("--models", type=str, nargs="+", default=["Qwen", "Gemma", "Llama"],
                       choices=["Qwen", "Gemma", "Llama"],
                       help="Which models to use (default: all three)")
    
    args = parser.parse_args()
    
    # Create results directory
    os.makedirs(args.results_dir, exist_ok=True)
    
    # Determine which levels to run
    if args.level == "all":
        levels = [1, 2, 3]
    else:
        levels = [int(args.level)]
    
    # Run experiments
    start_time = datetime.now()
    
    for level in levels:
        run_level_experiments(
            level=level,
            model_names=args.models,
            episodes_per_task=args.episodes,
            model_dirname=args.model_dirname,
            server_api=args.server_api,
            results_dir=args.results_dir,
        )
    
    end_time = datetime.now()
    total_duration = (end_time - start_time).total_seconds()
    
    # Analyze results
    analyze_results(args.results_dir)
    
    print(f"\n{'='*80}")
    print(f"All experiments completed in {total_duration/3600:.2f} hours!")
    print(f"{'='*80}\n")
