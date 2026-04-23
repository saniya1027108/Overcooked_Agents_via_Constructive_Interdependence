"""
Analyze Log Probabilities and Attention Patterns
Extract insights from heterogeneous experiment logs
"""

import json
import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List
from collections import defaultdict
import argparse


def load_experiment_logs(log_dir: str) -> List[Dict]:
    """Load all experiment JSON logs from directory"""
    logs = []
    
    for root, dirs, files in os.walk(log_dir):
        for file in files:
            if file.endswith('.json') and file.startswith('experiment_'):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r') as f:
                        log_data = json.load(f)
                        # Extract model info from path
                        path_parts = root.split('/')
                        if 'vs' in path_parts[-2]:
                            models = path_parts[-2].split('_vs_')
                            log_data['agent0_model'] = models[0]
                            log_data['agent1_model'] = models[1]
                        logs.append(log_data)
                except Exception as e:
                    print(f"Error loading {filepath}: {e}")
    
    return logs


def extract_log_probabilities(logs: List[Dict]) -> pd.DataFrame:
    """
    Extract log probability data from experiments.
    
    Returns DataFrame with columns:
    - episode_id
    - agent_id (0 or 1)
    - agent_model
    - timestamp
    - action
    - token
    - log_prob
    - rank (1=top choice, 2=second choice, etc.)
    """
    rows = []
    
    for log_idx, log in enumerate(logs):
        episode_id = f"ep_{log_idx}"
        agent0_model = log.get('agent0_model', 'unknown')
        agent1_model = log.get('agent1_model', 'unknown')
        
        for turn in log.get('content', []):
            timestamp = turn.get('timestamp', -1)
            
            for agent_id in [0, 1]:
                agent_model = agent0_model if agent_id == 0 else agent1_model
                
                generation_details = turn.get('content', {}).get('generation_details', [[]])[agent_id]
                
                for gen_detail in generation_details:
                    action = gen_detail.get('action', '')
                    log_probs = gen_detail.get('log_probs', [])
                    
                    for token_data in log_probs:
                        # Add chosen token
                        rows.append({
                            'episode_id': episode_id,
                            'agent_id': agent_id,
                            'agent_model': agent_model,
                            'timestamp': timestamp,
                            'action': action,
                            'token': token_data.get('token', ''),
                            'log_prob': token_data.get('logprob', 0.0),
                            'rank': 1,
                        })
                        
                        # Add alternative tokens
                        for rank, alt in enumerate(token_data.get('top_logprobs', [])[:5], start=1):
                            if rank > 1:  # Skip first one (already added)
                                rows.append({
                                    'episode_id': episode_id,
                                    'agent_id': agent_id,
                                    'agent_model': agent_model,
                                    'timestamp': timestamp,
                                    'action': action,
                                    'token': alt.get('token', ''),
                                    'log_prob': alt.get('logprob', 0.0),
                                    'rank': rank,
                                })
    
    return pd.DataFrame(rows)


def extract_communication_patterns(logs: List[Dict]) -> pd.DataFrame:
    """
    Extract communication patterns: how often agents communicate.
    
    Returns DataFrame with:
    - episode_id
    - agent0_model
    - agent1_model
    - agent_id
    - total_communication_turns
    - communication_initiated (count)
    - communication_responded (count)
    """
    rows = []
    
    for log_idx, log in enumerate(logs):
        episode_id = f"ep_{log_idx}"
        agent0_model = log.get('agent0_model', 'unknown')
        agent1_model = log.get('agent1_model', 'unknown')
        
        for turn in log.get('content', []):
            timestamp = turn.get('timestamp', -1)
            
            for agent_id in [0, 1]:
                comm_data = turn.get('statistical_data', {}).get('communication', [{}])[agent_id]
                
                rows.append({
                    'episode_id': episode_id,
                    'agent0_model': agent0_model,
                    'agent1_model': agent1_model,
                    'agent_id': agent_id,
                    'agent_model': agent0_model if agent_id == 0 else agent1_model,
                    'timestamp': timestamp,
                    'communication_calls': comm_data.get('call', 0),
                    'num_turns': len(comm_data.get('turn', [])),
                })
    
    return pd.DataFrame(rows)


def analyze_token_confidence(df_probs: pd.DataFrame) -> pd.DataFrame:
    """
    Analyze token-level confidence (probability of top choice).
    """
    # Filter to only top choices (rank 1)
    df_top = df_probs[df_probs['rank'] == 1].copy()
    
    # Convert log prob to probability
    df_top['prob'] = np.exp(df_top['log_prob'])
    
    # Group by model
    summary = df_top.groupby('agent_model').agg({
        'prob': ['mean', 'std', 'min', 'max'],
        'token': 'count'
    }).round(4)
    
    return summary


def plot_confidence_by_model(df_probs: pd.DataFrame, output_dir: str):
    """
    Plot token confidence distributions by model.
    """
    df_top = df_probs[df_probs['rank'] == 1].copy()
    df_top['prob'] = np.exp(df_top['log_prob'])
    
    plt.figure(figsize=(12, 6))
    
    # Violin plot
    sns.violinplot(data=df_top, x='agent_model', y='prob')
    plt.title('Token Confidence Distribution by Model')
    plt.ylabel('Probability of Top Token')
    plt.xlabel('Model')
    plt.xticks(rotation=15)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'token_confidence_by_model.png'), dpi=300)
    plt.close()
    
    print(f"Saved: token_confidence_by_model.png")


def plot_communication_patterns(df_comm: pd.DataFrame, output_dir: str):
    """
    Plot communication patterns across model combinations.
    """
    # Aggregate by episode and agent
    comm_summary = df_comm.groupby(['episode_id', 'agent0_model', 'agent1_model', 'agent_id']).agg({
        'communication_calls': 'sum',
        'num_turns': 'sum',
    }).reset_index()
    
    # Pivot for heatmap
    pivot_data = comm_summary.groupby(['agent0_model', 'agent1_model'])['num_turns'].mean().unstack(fill_value=0)
    
    plt.figure(figsize=(10, 8))
    sns.heatmap(pivot_data, annot=True, fmt='.1f', cmap='YlOrRd', cbar_kws={'label': 'Avg Communication Turns'})
    plt.title('Average Communication Turns per Episode\n(Agent 0 Model vs Agent 1 Model)')
    plt.xlabel('Agent 1 Model (Assistant)')
    plt.ylabel('Agent 0 Model (Chef)')
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'communication_heatmap.png'), dpi=300)
    plt.close()
    
    print(f"Saved: communication_heatmap.png")


def analyze_uncertainty_by_action(df_probs: pd.DataFrame) -> pd.DataFrame:
    """
    Analyze model uncertainty by action type.
    """
    df_top = df_probs[df_probs['rank'] == 1].copy()
    df_top['prob'] = np.exp(df_top['log_prob'])
    
    # Extract action type (e.g., "pickup", "put", "wait")
    df_top['action_type'] = df_top['action'].str.extract(r'^([a-z_]+)', expand=False)
    
    summary = df_top.groupby(['agent_model', 'action_type']).agg({
        'prob': ['mean', 'std', 'count']
    }).round(4)
    
    return summary


def generate_report(log_dir: str, output_dir: str):
    """
    Generate comprehensive analysis report.
    """
    os.makedirs(output_dir, exist_ok=True)
    
    print("Loading experiment logs...")
    logs = load_experiment_logs(log_dir)
    print(f"Loaded {len(logs)} experiment logs")
    
    if len(logs) == 0:
        print("No logs found!")
        return
    
    print("\nExtracting log probabilities...")
    df_probs = extract_log_probabilities(logs)
    print(f"Extracted {len(df_probs)} token probability records")
    
    print("\nExtracting communication patterns...")
    df_comm = extract_communication_patterns(logs)
    print(f"Extracted {len(df_comm)} communication records")
    
    # Save raw data
    df_probs.to_csv(os.path.join(output_dir, 'log_probabilities.csv'), index=False)
    df_comm.to_csv(os.path.join(output_dir, 'communication_patterns.csv'), index=False)
    print("\nSaved raw data CSVs")
    
    # Analyze and visualize
    print("\nAnalyzing token confidence...")
    confidence_summary = analyze_token_confidence(df_probs)
    print(confidence_summary)
    confidence_summary.to_csv(os.path.join(output_dir, 'confidence_summary.csv'))
    
    print("\nAnalyzing uncertainty by action...")
    uncertainty_summary = analyze_uncertainty_by_action(df_probs)
    print(uncertainty_summary.head(20))
    uncertainty_summary.to_csv(os.path.join(output_dir, 'uncertainty_by_action.csv'))
    
    print("\nGenerating visualizations...")
    plot_confidence_by_model(df_probs, output_dir)
    plot_communication_patterns(df_comm, output_dir)
    
    # Generate summary report
    report_path = os.path.join(output_dir, 'analysis_report.txt')
    with open(report_path, 'w') as f:
        f.write("="*80 + "\n")
        f.write("Heterogeneous LLM Analysis Report\n")
        f.write("="*80 + "\n\n")
        
        f.write(f"Total episodes analyzed: {len(logs)}\n")
        f.write(f"Total token predictions: {len(df_probs[df_probs['rank']==1])}\n")
        f.write(f"Total communication events: {df_comm['num_turns'].sum()}\n\n")
        
        f.write("Token Confidence by Model:\n")
        f.write(confidence_summary.to_string())
        f.write("\n\n")
        
        f.write("Top 20 Action Types by Uncertainty:\n")
        f.write(uncertainty_summary.head(20).to_string())
        f.write("\n")
    
    print(f"\nAnalysis complete! Report saved to: {report_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze heterogeneous experiment logs")
    parser.add_argument("--log_dir", type=str, required=True,
                       help="Directory containing experiment JSON logs")
    parser.add_argument("--output_dir", type=str, default="analysis_output",
                       help="Directory to save analysis results")
    
    args = parser.parse_args()
    
    generate_report(args.log_dir, args.output_dir)
