"""
case_study_finder.py
--------------------
Identify interesting episodes for case studies:
1. High TES, Low CI Density (task success without genuine collaboration)
2. Low TES, High CI Density (strong collaboration but failed task)
3. High TES, High CI Density (ideal collaboration)
4. Mismatched IC/RC and AI Rate (communication vs structural coordination)

Usage:
    python case_study_finder.py \
        --data analysis_results/merged_metrics.csv \
        --output analysis_results/case_studies/
"""

import argparse
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import json


def identify_case_studies(df, output_dir):
    """Identify episodes for case studies based on metric patterns."""
    
    # Check required columns
    required = ['total_score', 'interdependence_density', 'constructive']
    if not all(col in df.columns for col in required):
        print(f"Warning: Missing required columns. Available: {df.columns.tolist()}")
        return
    
    # Filter to complete cases
    subset = df[['model', 'order', 'level', 'episode_id', 'file', 
                 'total_score', 'interdependence_density', 'constructive',
                 'accepted_dependency_rate', 'total_interdependencies']].dropna()
    
    if len(subset) == 0:
        print("No complete cases found")
        return
    
    # Compute percentiles for categorization
    score_high = subset['total_score'].quantile(0.75)
    score_low = subset['total_score'].quantile(0.25)
    ci_density_high = subset['interdependence_density'].quantile(0.75)
    ci_density_low = subset['interdependence_density'].quantile(0.25)
    
    # Category 1: High Score, Low CI Density (Solo Success)
    solo_success = subset[
        (subset['total_score'] >= score_high) &
        (subset['interdependence_density'] <= ci_density_low)
    ].sort_values('interdependence_density')
    
    # Category 2: Low Score, High CI Density (Collaborative Failure)
    collab_failure = subset[
        (subset['total_score'] <= score_low) &
        (subset['interdependence_density'] >= ci_density_high)
    ].sort_values('total_score')
    
    # Category 3: High Score, High CI Density (Ideal Collaboration)
    ideal_collab = subset[
        (subset['total_score'] >= score_high) &
        (subset['interdependence_density'] >= ci_density_high)
    ].sort_values('interdependence_density', ascending=False)
    
    # Category 4: Low Score, Low CI Density (Independent Failure)
    indep_failure = subset[
        (subset['total_score'] <= score_low) &
        (subset['interdependence_density'] <= ci_density_low)
    ].sort_values('total_score')
    
    # Save case studies
    os.makedirs(output_dir, exist_ok=True)
    
    categories = {
        'solo_success': ('High Score, Low CI Density', solo_success),
        'collab_failure': ('Low Score, High CI Density', collab_failure),
        'ideal_collab': ('High Score, High CI Density', ideal_collab),
        'indep_failure': ('Low Score, Low CI Density', indep_failure)
    }
    
    summary = []
    
    for cat_name, (cat_desc, cat_df) in categories.items():
        if len(cat_df) > 0:
            output_file = os.path.join(output_dir, f'{cat_name}.csv')
            cat_df.to_csv(output_file, index=False)
            
            summary.append({
                'Category': cat_desc,
                'Count': len(cat_df),
                'File': f'{cat_name}.csv',
                'Top Example': cat_df.iloc[0]['file'] if len(cat_df) > 0 else 'N/A'
            })
            
            print(f"\n{cat_desc}: {len(cat_df)} episodes")
            print(f"  Saved to: {output_file}")
            if len(cat_df) > 0:
                print(f"  Top example: {cat_df.iloc[0]['file']}")
                print(f"    Score: {cat_df.iloc[0]['total_score']:.1f}, "
                      f"CI Density: {cat_df.iloc[0]['interdependence_density']:.3f}")
    
    # Save summary
    summary_df = pd.DataFrame(summary)
    summary_file = os.path.join(output_dir, 'case_study_summary.md')
    
    with open(summary_file, 'w') as f:
        f.write("# Case Study Categories\n\n")
        f.write(summary_df.to_markdown(index=False))
        f.write("\n\n## Analysis Guide\n\n")
        f.write("### 1. Solo Success (High Score, Low CI)\n")
        f.write("**Question**: How did agents achieve high scores without structural interdependence?\n")
        f.write("- Check if agents divided tasks spatially (one cooks, one delivers)\n")
        f.write("- Look for parallel work without handoffs\n")
        f.write("- May indicate task decomposability\n\n")
        
        f.write("### 2. Collaborative Failure (Low Score, High CI)\n")
        f.write("**Question**: Why did high interdependence not translate to success?\n")
        f.write("- Check for coordination errors (timing issues)\n")
        f.write("- Look for non-constructive interdependencies\n")
        f.write("- May indicate communication breakdowns\n\n")
        
        f.write("### 3. Ideal Collaboration (High Score, High CI)\n")
        f.write("**Question**: What characterizes successful genuine collaboration?\n")
        f.write("- Analyze timing of handoffs\n")
        f.write("- Check acceptance rates\n")
        f.write("- Benchmark for optimal behavior\n\n")
        
        f.write("### 4. Independent Failure (Low Score, Low CI)\n")
        f.write("**Question**: Did lack of coordination cause failure?\n")
        f.write("- Check if agents blocked each other\n")
        f.write("- Look for redundant work\n")
        f.write("- May indicate need for better communication\n")
    
    print(f"\n✓ Case study summary saved to: {summary_file}")
    
    return subset


def visualize_case_studies(df, output_path):
    """Create quadrant plot showing case study categories."""
    
    if 'total_score' not in df.columns or 'interdependence_density' not in df.columns:
        print("Cannot create visualization: missing required columns")
        return
    
    subset = df[['total_score', 'interdependence_density', 'level']].dropna()
    
    if len(subset) == 0:
        print("No data for visualization")
        return
    
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Compute median lines
    score_median = subset['total_score'].median()
    ci_median = subset['interdependence_density'].median()
    
    # Plot by level if available
    if 'level' in subset.columns:
        for level in subset['level'].unique():
            level_data = subset[subset['level'] == level]
            ax.scatter(level_data['total_score'], level_data['interdependence_density'],
                      label=level, alpha=0.6, s=100)
    else:
        ax.scatter(subset['total_score'], subset['interdependence_density'],
                  alpha=0.6, s=100)
    
    # Add median lines
    ax.axvline(score_median, color='gray', linestyle='--', alpha=0.5, linewidth=2)
    ax.axhline(ci_median, color='gray', linestyle='--', alpha=0.5, linewidth=2)
    
    # Add quadrant labels
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    
    label_style = dict(fontsize=11, style='italic', alpha=0.7,
                      bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.3))
    
    ax.text(xlim[0] + (score_median - xlim[0])*0.5, 
            ylim[1] - (ylim[1] - ci_median)*0.2,
            'Independent\nFailure', ha='center', **label_style)
    
    ax.text(xlim[1] - (xlim[1] - score_median)*0.5,
            ylim[1] - (ylim[1] - ci_median)*0.2,
            'Solo\nSuccess', ha='center', **label_style)
    
    ax.text(xlim[0] + (score_median - xlim[0])*0.5,
            ylim[0] + (ci_median - ylim[0])*0.3,
            'Collaborative\nFailure', ha='center', **label_style)
    
    ax.text(xlim[1] - (xlim[1] - score_median)*0.5,
            ylim[0] + (ci_median - ylim[0])*0.3,
            'Ideal\nCollaboration', ha='center', **label_style)
    
    ax.set_xlabel('Task Score', fontsize=12)
    ax.set_ylabel('CI Density (Constructive Interdependence)', fontsize=12)
    ax.set_title('Case Study Quadrants: Task Success vs Genuine Collaboration', 
                fontsize=14, pad=20)
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  Saved quadrant plot: {output_path}")
    plt.close()


def main():
    parser = argparse.ArgumentParser(
        description="Identify episodes for case studies"
    )
    parser.add_argument('--data', required=True, help='Merged metrics CSV')
    parser.add_argument('--output', required=True, help='Output directory for case studies')
    
    args = parser.parse_args()
    
    print("Loading merged data...")
    df = pd.read_csv(args.data)
    print(f"  Loaded {len(df)} episodes")
    
    print("\nIdentifying case study episodes...")
    subset = identify_case_studies(df, args.output)
    
    if subset is not None:
        print("\nGenerating visualization...")
        visualize_case_studies(subset, os.path.join(args.output, 'case_study_quadrants.png'))
        
        print(f"\n✓ Case study analysis complete!")
        print(f"  Next step: Manually review episode logs for selected cases")


if __name__ == '__main__':
    main()
