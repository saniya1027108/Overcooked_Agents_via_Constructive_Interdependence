#!/usr/bin/env python3
"""
Quick Example: Heterogeneous LLM Agents
Demonstrates a simple heterogeneous experiment setup
"""

import os
import sys
sys.path.insert(0, 'src')

from heterogeneous_main import main
import argparse

def run_example():
    """
    Run a simple example with Qwen (Chef) vs Gemma (Assistant)
    """
    
    print("="*80)
    print("Heterogeneous LLM Agent Example")
    print("="*80)
    print("\nThis example runs:")
    print("  - Agent 0 (Chef):      Qwen 2.5 7B")
    print("  - Agent 1 (Assistant): Gemma 2 9B")
    print("  - Task:                boiled_egg (Level 1)")
    print("  - Episodes:            1")
    print("\nMake sure you have:")
    print("  1. vLLM server running on port 8000")
    print("  2. Models downloaded to ../models/")
    print("="*80)
    print()
    
    # Simulate command line arguments
    class Args:
        layout = 'new_env'
        horizon = 120
        episode = 1
        p0_model = 'Qwen/Qwen2.5-7B-Instruct'
        p1_model = 'google/gemma-2-9b-it'
        retrival_method = 'recent_k'
        K = 0
        model_dirname = '../models'
        local_server_api = 'http://localhost:8000/v1'
        mode = 'exp'
        test_mode = 'fix_task'
        order = 'boiled_egg'
        statistics_save_dir = 'heterogeneous_data_example'
    
    args = Args()
    variant = vars(args)
    
    # Run experiment
    try:
        results = main(variant)
        
        print("\n" + "="*80)
        print("Experiment Complete!")
        print("="*80)
        print(f"Results: {results}")
        print(f"\nLogs saved to: {args.statistics_save_dir}/")
        print(f"{args.p0_model}_vs_{args.p1_model}/{args.order}/")
        print("\nNext steps:")
        print("1. Review the generated JSON log file")
        print("2. Run analysis:")
        print(f"   python src/analyze_probabilities.py --log_dir {args.statistics_save_dir}")
        print("3. Run more combinations with run_heterogeneous_experiments.py")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check if vLLM server is running:")
        print("   curl http://localhost:8000/v1/models")
        print("2. Verify models are downloaded")
        print("3. Check logs for detailed error messages")
        return 1
    
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run example heterogeneous experiment")
    parser.add_argument("--quick-test", action="store_true",
                       help="Run with wait actions only (no actual game logic)")
    
    args = parser.parse_args()
    
    if args.quick_test:
        print("Quick test mode - using simplified setup")
        # Could implement a mock version here
    
    exit_code = run_example()
    sys.exit(exit_code)
