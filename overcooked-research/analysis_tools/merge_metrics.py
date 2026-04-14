"""
merge_metrics.py
-----------------
Merge Collab-Overcooked evaluation metrics (TES, IC, RC) with 
interdependence metrics (CI, AI, NCI) for correlation analysis.

Usage:
    python merge_metrics.py \
        --interdependence results/all_levels_results.csv \
        --collab eval_result/statistics_data.csv \
        --output analysis_results/merged_metrics.csv
"""

import argparse
import pandas as pd
import os


def merge_metrics(interdependence_csv, collab_csv, output_csv):
    """
    Merge interdependence metrics with Collab-Overcooked metrics.
    
    Matches on (model, order, episode_identifier).
    """
    print("Loading interdependence results...")
    inter_df = pd.read_csv(interdependence_csv)
    
    print("Loading Collab-Overcooked evaluation results...")
    collab_df = pd.read_csv(collab_csv)
    
    # Extract episode identifier from filename (assuming format: experiment_TIMESTAMP_ORDER.json)
    inter_df['episode_id'] = inter_df['file'].str.extract(r'experiment_(.+)\.json')[0]
    
    # If Collab-Overcooked has similar filename structure, extract it
    if 'file' in collab_df.columns:
        collab_df['episode_id'] = collab_df['file'].str.extract(r'experiment_(.+)\.json')[0]
    elif 'episode' in collab_df.columns:
        collab_df['episode_id'] = collab_df['episode']
    
    # Merge on model, order, and episode_id
    merge_keys = []
    if 'model' in collab_df.columns:
        merge_keys.append('model')
    if 'order' in collab_df.columns:
        merge_keys.append('order')
    merge_keys.append('episode_id')
    
    print(f"Merging on keys: {merge_keys}")
    
    merged_df = pd.merge(
        inter_df,
        collab_df,
        on=merge_keys,
        how='outer',
        suffixes=('_inter', '_collab')
    )
    
    # Reorder columns for clarity
    key_columns = ['model', 'order', 'level', 'episode_id', 'succeeded']
    interdep_columns = [
        'constructive', 'non_constructive', 'looping', 'irrelevant',
        'total_interdependencies', 'total_triggered_placements',
        'interdependence_density', 'accepted_dependency_rate'
    ]
    collab_columns = [col for col in merged_df.columns 
                     if col.startswith('mean_') or col in ['initiate_collaboration', 'respond_collaboration']]
    
    other_columns = [col for col in merged_df.columns 
                    if col not in key_columns + interdep_columns + collab_columns]
    
    column_order = key_columns + interdep_columns + collab_columns + other_columns
    merged_df = merged_df[[col for col in column_order if col in merged_df.columns]]
    
    # Save merged results
    os.makedirs(os.path.dirname(os.path.abspath(output_csv)), exist_ok=True)
    merged_df.to_csv(output_csv, index=False)
    
    print(f"\n✓ Merged metrics saved to: {output_csv}")
    print(f"  Total episodes: {len(merged_df)}")
    print(f"  Complete cases (both datasets): {merged_df.notna().all(axis=1).sum()}")
    
    return merged_df


def main():
    parser = argparse.ArgumentParser(
        description="Merge interdependence and Collab-Overcooked metrics",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--interdependence',
        required=True,
        help='Path to interdependence results CSV'
    )
    parser.add_argument(
        '--collab',
        required=True,
        help='Path to Collab-Overcooked evaluation CSV'
    )
    parser.add_argument(
        '--output',
        required=True,
        help='Output path for merged CSV'
    )
    
    args = parser.parse_args()
    merge_metrics(args.interdependence, args.collab, args.output)


if __name__ == '__main__':
    main()
