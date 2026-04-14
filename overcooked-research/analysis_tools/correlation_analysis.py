"""
correlation_analysis.py
-----------------------
Analyze correlations between Collab-Overcooked metrics (TES, IC, RC) 
and interdependence metrics (CI density, acceptance rate).

Generates:
- Correlation matrix (Pearson & Spearman)
- Statistical significance tests
- Scatter plots with regression lines

Usage:
    python correlation_analysis.py \
        --data analysis_results/merged_metrics.csv \
        --output analysis_results/correlations/
"""

import argparse
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import pearsonr, spearmanr
import os


def compute_correlations(df, method='pearson'):
    """Compute correlation matrix with p-values."""
    metrics_of_interest = {
        # Collab-Overcooked metrics
        'mean_f1_agent_0': 'TES_Agent0',
        'mean_f1_agent_1': 'TES_Agent1',
        'initiate_collaboration': 'IC',
        'respond_collaboration': 'RC',
        'total_score': 'Task_Score',
        # Interdependence metrics
        'constructive': 'CI_Count',
        'interdependence_density': 'CI_Density',
        'accepted_dependency_rate': 'AI_Rate',
        'total_triggered_placements': 'Trigger_Count',
        'non_constructive': 'NCI_Count'
    }
    
    # Filter to available columns
    available_cols = {k: v for k, v in metrics_of_interest.items() if k in df.columns}
    
    if len(available_cols) < 2:
        print(f"Warning: Only {len(available_cols)} metrics found in dataframe")
        return None, None
    
    # Create subset with renamed columns
    subset = df[list(available_cols.keys())].rename(columns=available_cols)
    subset = subset.dropna()
    
    if len(subset) == 0:
        print("Warning: No complete cases found after dropping NAs")
        return None, None
    
    # Compute correlation matrix
    n = len(subset.columns)
    corr_matrix = np.zeros((n, n))
    pval_matrix = np.zeros((n, n))
    
    for i, col1 in enumerate(subset.columns):
        for j, col2 in enumerate(subset.columns):
            if method == 'pearson':
                corr, pval = pearsonr(subset[col1], subset[col2])
            else:
                corr, pval = spearmanr(subset[col1], subset[col2])
            corr_matrix[i, j] = corr
            pval_matrix[i, j] = pval
    
    corr_df = pd.DataFrame(corr_matrix, index=subset.columns, columns=subset.columns)
    pval_df = pd.DataFrame(pval_matrix, index=subset.columns, columns=subset.columns)
    
    return corr_df, pval_df


def plot_correlation_heatmap(corr_df, pval_df, output_path, method='pearson'):
    """Create annotated correlation heatmap."""
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Create annotation matrix (correlation + significance stars)
    annot = corr_df.copy().astype(str)
    for i in range(len(corr_df)):
        for j in range(len(corr_df)):
            corr_val = corr_df.iloc[i, j]
            p_val = pval_df.iloc[i, j]
            
            # Add significance stars
            stars = ''
            if p_val < 0.001:
                stars = '***'
            elif p_val < 0.01:
                stars = '**'
            elif p_val < 0.05:
                stars = '*'
            
            annot.iloc[i, j] = f'{corr_val:.2f}{stars}'
    
    sns.heatmap(
        corr_df,
        annot=annot,
        fmt='',
        cmap='RdBu_r',
        center=0,
        vmin=-1,
        vmax=1,
        square=True,
        linewidths=0.5,
        cbar_kws={'label': f'{method.capitalize()} Correlation'},
        ax=ax
    )
    
    ax.set_title(
        f'{method.capitalize()} Correlations: Collab Metrics vs Interdependence\n'
        f'* p<0.05, ** p<0.01, *** p<0.001',
        fontsize=14,
        pad=20
    )
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  Saved heatmap: {output_path}")
    plt.close()


def plot_scatter_grid(df, output_path):
    """Create scatter plot grid for key relationships."""
    
    # Key relationships to visualize
    relationships = [
        ('total_score', 'constructive', 'Task Score', 'CI Count'),
        ('total_score', 'interdependence_density', 'Task Score', 'CI Density'),
        ('mean_f1_agent_0', 'interdependence_density', 'TES Agent 0', 'CI Density'),
        ('initiate_collaboration', 'constructive', 'Initiate Collab', 'CI Count'),
        ('respond_collaboration', 'accepted_dependency_rate', 'Respond Collab', 'AI Rate'),
        ('total_score', 'accepted_dependency_rate', 'Task Score', 'AI Rate'),
    ]
    
    # Filter to available relationships
    available_rels = [
        (x, y, xl, yl) for x, y, xl, yl in relationships 
        if x in df.columns and y in df.columns
    ]
    
    if len(available_rels) == 0:
        print("Warning: No relationships available for scatter plots")
        return
    
    n_plots = len(available_rels)
    n_cols = 3
    n_rows = (n_plots + n_cols - 1) // n_cols
    
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(15, 5 * n_rows))
    axes = axes.flatten() if n_plots > 1 else [axes]
    
    for idx, (x_col, y_col, x_label, y_label) in enumerate(available_rels):
        ax = axes[idx]
        
        # Filter out NaN values
        plot_df = df[[x_col, y_col]].dropna()
        
        if len(plot_df) == 0:
            continue
        
        # Scatter plot
        ax.scatter(plot_df[x_col], plot_df[y_col], alpha=0.6, s=50)
        
        # Regression line
        z = np.polyfit(plot_df[x_col], plot_df[y_col], 1)
        p = np.poly1d(z)
        x_line = np.linspace(plot_df[x_col].min(), plot_df[x_col].max(), 100)
        ax.plot(x_line, p(x_line), "r--", alpha=0.8, linewidth=2)
        
        # Compute correlation
        corr, pval = pearsonr(plot_df[x_col], plot_df[y_col])
        
        ax.set_xlabel(x_label, fontsize=11)
        ax.set_ylabel(y_label, fontsize=11)
        ax.set_title(f'r={corr:.3f}, p={pval:.4f}', fontsize=10)
        ax.grid(True, alpha=0.3)
    
    # Hide unused subplots
    for idx in range(len(available_rels), len(axes)):
        axes[idx].axis('off')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  Saved scatter grid: {output_path}")
    plt.close()


def generate_correlation_table(corr_df, pval_df, output_path):
    """Generate markdown table of key correlations."""
    
    # Focus on cross-correlations (Collab metrics vs Interdependence metrics)
    collab_metrics = ['TES_Agent0', 'TES_Agent1', 'IC', 'RC', 'Task_Score']
    interdep_metrics = ['CI_Count', 'CI_Density', 'AI_Rate', 'NCI_Count']
    
    available_collab = [m for m in collab_metrics if m in corr_df.columns]
    available_interdep = [m for m in interdep_metrics if m in corr_df.columns]
    
    with open(output_path, 'w') as f:
        f.write("# Correlation Analysis: Collab-Overcooked vs Interdependence Metrics\n\n")
        f.write("## Key Findings\n\n")
        
        # Extract key correlations
        key_findings = []
        for collab in available_collab:
            for interdep in available_interdep:
                if collab in corr_df.index and interdep in corr_df.columns:
                    corr = corr_df.loc[collab, interdep]
                    pval = pval_df.loc[collab, interdep]
                    
                    sig = ''
                    if pval < 0.001:
                        sig = '***'
                    elif pval < 0.01:
                        sig = '**'
                    elif pval < 0.05:
                        sig = '*'
                    
                    key_findings.append({
                        'Collab Metric': collab,
                        'Interdep Metric': interdep,
                        'Correlation': f'{corr:.3f}{sig}',
                        'p-value': f'{pval:.4f}'
                    })
        
        findings_df = pd.DataFrame(key_findings)
        f.write(findings_df.to_markdown(index=False))
        f.write("\n\n*Significance: * p<0.05, ** p<0.01, *** p<0.001*\n\n")
        
        f.write("## Interpretation Guide\n\n")
        f.write("- **Strong Positive** (r > 0.7): High collab metric → high interdependence\n")
        f.write("- **Weak/No Correlation** (|r| < 0.3): Metrics capture different aspects\n")
        f.write("- **Negative Correlation** (r < -0.3): Inverse relationship (unexpected?)\n\n")
    
    print(f"  Saved correlation table: {output_path}")


def analyze_by_complexity(df, output_path):
    """Analyze how correlations change across complexity levels."""
    
    if 'level' not in df.columns:
        print("Warning: 'level' column not found, skipping complexity analysis")
        return
    
    levels = df['level'].unique()
    
    fig, axes = plt.subplots(1, len(levels), figsize=(6 * len(levels), 5))
    if len(levels) == 1:
        axes = [axes]
    
    for idx, level in enumerate(sorted(levels)):
        level_df = df[df['level'] == level]
        
        if 'total_score' in level_df.columns and 'interdependence_density' in level_df.columns:
            plot_data = level_df[['total_score', 'interdependence_density']].dropna()
            
            if len(plot_data) > 0:
                ax = axes[idx]
                ax.scatter(plot_data['total_score'], plot_data['interdependence_density'], 
                          alpha=0.6, s=50)
                
                if len(plot_data) > 2:
                    z = np.polyfit(plot_data['total_score'], plot_data['interdependence_density'], 1)
                    p = np.poly1d(z)
                    x_line = np.linspace(plot_data['total_score'].min(), 
                                       plot_data['total_score'].max(), 100)
                    ax.plot(x_line, p(x_line), "r--", alpha=0.8, linewidth=2)
                    
                    corr, pval = pearsonr(plot_data['total_score'], 
                                         plot_data['interdependence_density'])
                    ax.set_title(f'{level}\nr={corr:.3f}, p={pval:.4f}, n={len(plot_data)}')
                else:
                    ax.set_title(f'{level}\nn={len(plot_data)}')
                
                ax.set_xlabel('Task Score')
                ax.set_ylabel('CI Density')
                ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  Saved complexity analysis: {output_path}")
    plt.close()


def main():
    parser = argparse.ArgumentParser(
        description="Correlation analysis between Collab and Interdependence metrics"
    )
    parser.add_argument('--data', required=True, help='Merged metrics CSV')
    parser.add_argument('--output', required=True, help='Output directory for plots')
    
    args = parser.parse_args()
    
    # Load data
    print("Loading merged data...")
    df = pd.read_csv(args.data)
    print(f"  Loaded {len(df)} episodes")
    
    # Create output directory
    os.makedirs(args.output, exist_ok=True)
    
    # Compute correlations
    print("\nComputing Pearson correlations...")
    pearson_corr, pearson_pval = compute_correlations(df, method='pearson')
    
    print("Computing Spearman correlations...")
    spearman_corr, spearman_pval = compute_correlations(df, method='spearman')
    
    if pearson_corr is not None:
        # Generate visualizations
        print("\nGenerating visualizations...")
        plot_correlation_heatmap(
            pearson_corr, pearson_pval,
            os.path.join(args.output, 'pearson_heatmap.png'),
            method='pearson'
        )
        plot_correlation_heatmap(
            spearman_corr, spearman_pval,
            os.path.join(args.output, 'spearman_heatmap.png'),
            method='spearman'
        )
        
        plot_scatter_grid(df, os.path.join(args.output, 'scatter_relationships.png'))
        
        generate_correlation_table(
            pearson_corr, pearson_pval,
            os.path.join(args.output, 'correlation_table.md')
        )
        
        analyze_by_complexity(df, os.path.join(args.output, 'complexity_analysis.png'))
        
        print(f"\n✓ Analysis complete! Results saved to: {args.output}")
    else:
        print("\nError: Could not compute correlations")


if __name__ == '__main__':
    main()
