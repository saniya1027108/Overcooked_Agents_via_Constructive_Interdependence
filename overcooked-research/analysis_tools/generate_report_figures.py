"""
generate_report_figures.py
---------------------------
Generate publication-quality figures for the project report.

Creates:
1. Model comparison across all metrics
2. Level complexity analysis
3. Metric relationships
4. Distribution plots

Usage:
    python generate_report_figures.py \
        --data ../results/analysis_results/merged_metrics.csv \
        --output ../results/report_figures/
"""

import argparse
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os

# Set publication style
sns.set_style("whitegrid")
plt.rcParams['figure.dpi'] = 300
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9


def figure1_model_comparison(df, output_dir):
    """Figure 1: Model comparison across key metrics."""
    
    metrics = {
        'total_score': 'Task Score',
        'interdependence_density': 'CI Density',
        'accepted_dependency_rate': 'Acceptance Rate',
        'constructive': 'CI Count'
    }
    
    available_metrics = {k: v for k, v in metrics.items() if k in df.columns}
    
    if 'model' not in df.columns or len(available_metrics) == 0:
        print("Cannot create model comparison: missing columns")
        return
    
    n_metrics = len(available_metrics)
    fig, axes = plt.subplots(1, n_metrics, figsize=(4 * n_metrics, 4))
    
    if n_metrics == 1:
        axes = [axes]
    
    for idx, (metric, label) in enumerate(available_metrics.items()):
        ax = axes[idx]
        
        # Box plot
        df.boxplot(column=metric, by='model', ax=ax, patch_artist=True)
        
        # Overlay individual points
        models = df['model'].unique()
        for i, model in enumerate(models):
            model_data = df[df['model'] == model][metric].dropna()
            x = np.random.normal(i + 1, 0.04, size=len(model_data))
            ax.scatter(x, model_data, alpha=0.3, s=20)
        
        ax.set_title(label)
        ax.set_xlabel('')
        ax.set_ylabel(label)
        plt.sca(ax)
        plt.xticks(rotation=45, ha='right')
    
    plt.suptitle('')  # Remove default title
    fig.suptitle('Model Comparison Across Key Metrics', fontsize=14, y=1.02)
    plt.tight_layout()
    
    output_path = os.path.join(output_dir, 'figure1_model_comparison.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  Saved: {output_path}")
    plt.close()


def figure2_complexity_effect(df, output_dir):
    """Figure 2: Effect of task complexity on collaboration."""
    
    if 'level' not in df.columns:
        print("Cannot create complexity analysis: missing 'level' column")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    # 2A: CI Density by Level
    ax = axes[0, 0]
    if 'interdependence_density' in df.columns:
        df.boxplot(column='interdependence_density', by='level', ax=ax)
        ax.set_title('(A) CI Density by Task Level')
        ax.set_xlabel('Task Complexity')
        ax.set_ylabel('CI Density')
        plt.sca(ax)
        plt.xticks(rotation=0)
    
    # 2B: CI Count by Level
    ax = axes[0, 1]
    if 'constructive' in df.columns:
        df.boxplot(column='constructive', by='level', ax=ax)
        ax.set_title('(B) CI Count by Task Level')
        ax.set_xlabel('Task Complexity')
        ax.set_ylabel('Constructive Interdependencies')
        plt.sca(ax)
        plt.xticks(rotation=0)
    
    # 2C: Task Score by Level
    ax = axes[1, 0]
    if 'total_score' in df.columns:
        df.boxplot(column='total_score', by='level', ax=ax)
        ax.set_title('(C) Task Success by Level')
        ax.set_xlabel('Task Complexity')
        ax.set_ylabel('Task Score')
        plt.sca(ax)
        plt.xticks(rotation=0)
    
    # 2D: Acceptance Rate by Level
    ax = axes[1, 1]
    if 'accepted_dependency_rate' in df.columns:
        df.boxplot(column='accepted_dependency_rate', by='level', ax=ax)
        ax.set_title('(D) Acceptance Rate by Level')
        ax.set_xlabel('Task Complexity')
        ax.set_ylabel('Acceptance Rate')
        plt.sca(ax)
        plt.xticks(rotation=0)
    
    plt.suptitle('')
    fig.suptitle('Effect of Task Complexity on Collaboration Metrics', 
                fontsize=14, y=0.995)
    plt.tight_layout()
    
    output_path = os.path.join(output_dir, 'figure2_complexity_effect.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  Saved: {output_path}")
    plt.close()


def figure3_metric_relationships(df, output_dir):
    """Figure 3: Relationships between Collab and Interdependence metrics."""
    
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    axes = axes.flatten()
    
    relationships = [
        ('total_score', 'interdependence_density', 'Task Score vs CI Density'),
        ('total_score', 'constructive', 'Task Score vs CI Count'),
        ('total_score', 'accepted_dependency_rate', 'Task Score vs Acceptance Rate'),
        ('mean_f1_agent_0', 'interdependence_density', 'TES Agent 0 vs CI Density'),
        ('initiate_collaboration', 'constructive', 'IC vs CI Count'),
        ('respond_collaboration', 'accepted_dependency_rate', 'RC vs Acceptance Rate'),
    ]
    
    plot_idx = 0
    for x_col, y_col, title in relationships:
        if x_col in df.columns and y_col in df.columns:
            ax = axes[plot_idx]
            plot_data = df[[x_col, y_col, 'model']].dropna()
            
            if len(plot_data) > 0:
                # Color by model if available
                if 'model' in plot_data.columns:
                    models = plot_data['model'].unique()
                    for model in models:
                        model_data = plot_data[plot_data['model'] == model]
                        ax.scatter(model_data[x_col], model_data[y_col], 
                                 label=model, alpha=0.6, s=50)
                else:
                    ax.scatter(plot_data[x_col], plot_data[y_col], alpha=0.6, s=50)
                
                # Regression line
                if len(plot_data) > 2:
                    z = np.polyfit(plot_data[x_col], plot_data[y_col], 1)
                    p = np.poly1d(z)
                    x_line = np.linspace(plot_data[x_col].min(), 
                                       plot_data[x_col].max(), 100)
                    ax.plot(x_line, p(x_line), "r--", alpha=0.8, linewidth=2)
                    
                    from scipy.stats import pearsonr
                    corr, pval = pearsonr(plot_data[x_col], plot_data[y_col])
                    ax.text(0.05, 0.95, f'r={corr:.3f}\np={pval:.4f}',
                           transform=ax.transAxes, fontsize=9,
                           verticalalignment='top',
                           bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
                
                ax.set_xlabel(x_col.replace('_', ' ').title())
                ax.set_ylabel(y_col.replace('_', ' ').title())
                ax.set_title(title, fontsize=10)
                ax.grid(True, alpha=0.3)
                
                if plot_idx == 0 and 'model' in plot_data.columns:
                    ax.legend(loc='lower right', fontsize=8)
            
            plot_idx += 1
    
    # Hide unused subplots
    for idx in range(plot_idx, len(axes)):
        axes[idx].axis('off')
    
    fig.suptitle('Relationships Between Collaboration and Interdependence Metrics',
                fontsize=14, y=0.995)
    plt.tight_layout()
    
    output_path = os.path.join(output_dir, 'figure3_metric_relationships.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  Saved: {output_path}")
    plt.close()


def figure4_distributions(df, output_dir):
    """Figure 4: Distribution of key metrics."""
    
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    metrics = [
        ('interdependence_density', 'CI Density'),
        ('constructive', 'CI Count'),
        ('total_score', 'Task Score'),
        ('accepted_dependency_rate', 'Acceptance Rate')
    ]
    
    for idx, (metric, label) in enumerate(metrics):
        if metric not in df.columns:
            continue
        
        ax = axes[idx // 2, idx % 2]
        
        # Histogram with KDE
        if 'model' in df.columns:
            for model in df['model'].unique():
                model_data = df[df['model'] == model][metric].dropna()
                ax.hist(model_data, alpha=0.5, label=model, bins=15)
        else:
            ax.hist(df[metric].dropna(), alpha=0.7, bins=15)
        
        ax.set_xlabel(label)
        ax.set_ylabel('Frequency')
        ax.set_title(f'Distribution of {label}')
        ax.legend()
        ax.grid(True, alpha=0.3)
    
    fig.suptitle('Distribution of Key Metrics', fontsize=14, y=0.995)
    plt.tight_layout()
    
    output_path = os.path.join(output_dir, 'figure4_distributions.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  Saved: {output_path}")
    plt.close()


def generate_summary_table(df, output_dir):
    """Generate summary statistics table."""
    
    if 'model' not in df.columns:
        print("Cannot create summary: missing 'model' column")
        return
    
    metrics_of_interest = {
        'total_score': 'Task Score',
        'interdependence_density': 'CI Density',
        'constructive': 'CI Count',
        'accepted_dependency_rate': 'Acceptance Rate',
        'mean_f1_agent_0': 'TES Agent 0',
        'mean_f1_agent_1': 'TES Agent 1',
        'initiate_collaboration': 'IC',
        'respond_collaboration': 'RC'
    }
    
    available_metrics = {k: v for k, v in metrics_of_interest.items() 
                        if k in df.columns}
    
    summary_rows = []
    
    for model in df['model'].unique():
        model_df = df[df['model'] == model]
        row = {'Model': model, 'N': len(model_df)}
        
        for metric, label in available_metrics.items():
            data = model_df[metric].dropna()
            if len(data) > 0:
                row[f'{label} (Mean±SD)'] = f'{data.mean():.2f}±{data.std():.2f}'
        
        summary_rows.append(row)
    
    summary_df = pd.DataFrame(summary_rows)
    
    # Save as CSV
    csv_path = os.path.join(output_dir, 'summary_table.csv')
    summary_df.to_csv(csv_path, index=False)
    
    # Save as Markdown
    md_path = os.path.join(output_dir, 'summary_table.md')
    with open(md_path, 'w') as f:
        f.write("# Summary Statistics by Model\n\n")
        f.write(summary_df.to_markdown(index=False))
        f.write("\n\n")
    
    print(f"  Saved: {csv_path}")
    print(f"  Saved: {md_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate publication-quality figures for report"
    )
    parser.add_argument('--data', required=True, help='Merged metrics CSV')
    parser.add_argument('--output', required=True, help='Output directory')
    
    args = parser.parse_args()
    
    print("Loading data...")
    df = pd.read_csv(args.data)
    print(f"  Loaded {len(df)} episodes")
    
    os.makedirs(args.output, exist_ok=True)
    
    print("\nGenerating figures...")
    figure1_model_comparison(df, args.output)
    figure2_complexity_effect(df, args.output)
    figure3_metric_relationships(df, args.output)
    figure4_distributions(df, args.output)
    
    print("\nGenerating summary table...")
    generate_summary_table(df, args.output)
    
    print(f"\n✓ All figures generated! Saved to: {args.output}")
    print("\nFigures created:")
    print("  - figure1_model_comparison.png")
    print("  - figure2_complexity_effect.png")
    print("  - figure3_metric_relationships.png")
    print("  - figure4_distributions.png")
    print("  - summary_table.csv")
    print("  - summary_table.md")


if __name__ == '__main__':
    main()
