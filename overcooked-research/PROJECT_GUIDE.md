# Beyond Task Success: Project Implementation Guide

## Project Goal
Evaluate whether LLM agents in Collab-Overcooked are genuinely collaborating or just completing tasks in parallel, using constructive interdependence (CI) metrics.

---

## Current Status

✅ **Completed:**
- [x] Interdependence analysis module set up
- [x] Baseline GPT-4o experiments run (120 episodes)
- [x] Analysis tools created

🔄 **In Progress:**
- [ ] Run experiments with multiple LLMs
- [ ] Merge TES/IC/RC with CI/AI/NCI metrics
- [ ] Correlation analysis
- [ ] Case study identification

---

## Repository Structure

```
overcooked-research/
├── Collab-Overcooked/          # LLM multi-agent benchmark
│   └── src/
│       ├── main.py             # Run experiments
│       ├── evaluation.py       # Compute TES, IC, RC
│       └── data/               # Experiment logs (JSON)
│
├── interdependence-overcooked/ # Symbolic interdependence analysis
│   ├── run_analysis.py         # CLI for CI analysis
│   ├── src/                    # Analysis modules
│   └── results/                # CI metrics (CSV)
│
├── analysis_tools/             # NEW: Project analysis scripts
│   ├── merge_metrics.py        # Merge Collab + Interdep metrics
│   ├── correlation_analysis.py # Compute correlations, generate plots
│   ├── case_study_finder.py   # Identify interesting episodes
│   └── run_multi_model_experiments.py  # Multi-LLM runner
│
└── results/                    # Analysis outputs
    ├── all_levels_results.csv  # Current interdependence results
    └── analysis_results/       # Will contain merged & analyzed data
```

---

## Workflow: Step-by-Step

### Phase 1: Run Multi-Model Experiments (Week 1-2)

#### 1a. Prepare API Keys

```bash
# For OpenAI models (GPT-4o, GPT-3.5-turbo)
echo "your-openai-api-key" > Collab-Overcooked/src/openai_key.txt

# For Anthropic models (Claude-3.5) - optional
export ANTHROPIC_API_KEY="your-anthropic-api-key"
```

#### 1b. Run Experiments

**Option A: Quick Test (2-3 tasks per level, 3 episodes each)**
```bash
cd overcooked-research/analysis_tools

python run_multi_model_experiments.py \
    --models gpt-4o gpt-3.5-turbo \
    --level all \
    --episodes 3
```

**Option B: Full Evaluation (6-10 tasks, 5 episodes each)**
```bash
python run_multi_model_experiments.py \
    --models gpt-4o gpt-3.5-turbo claude-3-5-sonnet \
    --tasks boiled_egg boiled_sweet_potato baked_bell_pepper \
           boiled_corn_slices baked_potato_slices \
           baked_bell_pepper_soup baked_carrot_soup baked_mushroom_soup \
    --episodes 5
```

**Expected time:** ~1-2 hours per model per task level (with API rate limits)

**Expected cost:**
- GPT-4o: ~$0.10-0.15 per episode
- GPT-3.5-turbo: ~$0.01-0.02 per episode
- Claude-3.5: ~$0.15-0.20 per episode

#### 1c. Run Collab-Overcooked Evaluation

After experiments complete, compute TES/IC/RC metrics:

```bash
cd Collab-Overcooked/src

# Evaluate each task
python evaluation.py --test_mode fix_task --model gpt-4o --order boiled_egg
python evaluation.py --test_mode fix_task --model gpt-3.5-turbo --order boiled_egg
# ... repeat for all tasks ...

# Aggregate results
python organize_result.py
python convert_result.py
```

This creates:
- `eval_result/statistics_data.csv` - Per-episode metrics
- `eval_result/converted_data.csv` - Aggregated by level

### Phase 2: Interdependence Analysis (Week 2-3)

#### 2a. Run Interdependence Analysis on New Data

```bash
cd ../interdependence-overcooked

# Analyze all models and tasks
python run_analysis.py \
    --log_dir ../Collab-Overcooked/src/data/ \
    --output results/multi_model_interdependence.csv
```

#### 2b. Verify Results

```bash
# Check episode counts
wc -l results/multi_model_interdependence.csv

# Preview
head -n 20 results/multi_model_interdependence.csv | column -t -s,
```

### Phase 3: Metric Merging & Correlation Analysis (Week 4-5)

#### 3a. Merge Metrics

```bash
cd ../analysis_tools

python merge_metrics.py \
    --interdependence ../interdependence-overcooked/results/multi_model_interdependence.csv \
    --collab ../Collab-Overcooked/src/eval_result/statistics_data.csv \
    --output ../results/analysis_results/merged_metrics.csv
```

**Output:** CSV with columns:
- Collab metrics: `mean_f1_agent_0`, `mean_f1_agent_1`, `initiate_collaboration`, `respond_collaboration`, `total_score`
- Interdependence metrics: `constructive`, `interdependence_density`, `accepted_dependency_rate`, `non_constructive`

#### 3b. Correlation Analysis

```bash
python correlation_analysis.py \
    --data ../results/analysis_results/merged_metrics.csv \
    --output ../results/analysis_results/correlations/
```

**Outputs:**
- `pearson_heatmap.png` - Correlation matrix with significance stars
- `spearman_heatmap.png` - Non-parametric correlations
- `scatter_relationships.png` - Key scatter plots with regression lines
- `correlation_table.md` - Markdown table for report
- `complexity_analysis.png` - How correlations change by level

#### 3c. Interpret Correlations

**Key questions from your proposal:**

1. **Do higher TES/IC/RC scores mean higher CI density?**
   - Look at correlation table: `TES_Agent0` vs `CI_Density`
   - Strong positive (r > 0.7): Metrics aligned
   - Weak (|r| < 0.3): Metrics capture different aspects ✓

2. **Does IC (Initiate Collaboration) correlate with CI Count?**
   - Check: `IC` vs `CI_Count`
   - If weak: Language-based coordination ≠ structural interdependence

3. **Does complexity affect CI density?**
   - View `complexity_analysis.png`
   - Expected: Level 3 has higher CI density than Level 1

### Phase 4: Case Study Identification (Week 5)

#### 4a. Find Interesting Episodes

```bash
python case_study_finder.py \
    --data ../results/analysis_results/merged_metrics.csv \
    --output ../results/analysis_results/case_studies/
```

**Outputs:**
- `solo_success.csv` - High TES, Low CI (your main interest!)
- `collab_failure.csv` - Low TES, High CI
- `ideal_collab.csv` - High TES, High CI
- `indep_failure.csv` - Low TES, Low CI
- `case_study_quadrants.png` - Visualization
- `case_study_summary.md` - Analysis guide

#### 4b. Manual Case Study Analysis

For episodes in `solo_success.csv`:

1. **Read experiment logs:**
   ```bash
   # Example: examine a high-TES, low-CI episode
   cat ../Collab-Overcooked/src/data/gpt-4o/boiled_egg/experiment_2026-03-28_10-41-33_boiled_egg.json | jq .
   ```

2. **Analyze agent behavior:**
   - Did agents divide tasks spatially? (one cooks, one delivers)
   - Were there parallel workflows without handoffs?
   - Did communication happen but not result in structural dependencies?

3. **Document findings:**
   - Screenshot key timesteps
   - Note agent reasoning (from LLM outputs)
   - Compare to high-CI episodes

### Phase 5: Visualization & Report (Week 6)

#### 5a. Additional Visualizations

```python
# Create custom plots (example)
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

df = pd.read_csv('../results/analysis_results/merged_metrics.csv')

# Model comparison
fig, axes = plt.subplots(1, 3, figsize=(15, 5))

for idx, metric in enumerate(['total_score', 'interdependence_density', 'accepted_dependency_rate']):
    df.boxplot(column=metric, by='model', ax=axes[idx])
    axes[idx].set_title(metric)

plt.tight_layout()
plt.savefig('../results/analysis_results/model_comparison.png', dpi=300)
```

#### 5b. Report Structure

Based on your proposal:

1. **Introduction**
   - Problem: TES doesn't measure genuine collaboration
   - Approach: Add CI analysis layer

2. **Background**
   - Collab-Overcooked benchmark
   - Constructive interdependence framework

3. **Methodology**
   - 4-step pipeline (log → symbolic → detect → merge)
   - Experimental design (models, tasks, episodes)

4. **Results**
   - Correlation analysis (answer Q1 from proposal)
   - Case studies (answer Q2: high TES, low CI examples)
   - Complexity effect (answer Q3: CI density vs task level)

5. **Discussion**
   - Do benchmark metrics capture collaboration?
   - When do agents "fake" cooperation?
   - Implications for LLM-MAS evaluation

---

## Quick Reference Commands

### Generate All Analysis Outputs
```bash
cd overcooked-research/analysis_tools

# 1. Merge metrics
python merge_metrics.py \
    --interdependence ../interdependence-overcooked/results/all_levels_results.csv \
    --collab ../Collab-Overcooked/src/eval_result/statistics_data.csv \
    --output ../results/analysis_results/merged_metrics.csv

# 2. Correlation analysis
python correlation_analysis.py \
    --data ../results/analysis_results/merged_metrics.csv \
    --output ../results/analysis_results/correlations/

# 3. Case studies
python case_study_finder.py \
    --data ../results/analysis_results/merged_metrics.csv \
    --output ../results/analysis_results/case_studies/
```

### Check Progress
```bash
# Episode counts by model
cd overcooked-research
find Collab-Overcooked/src/data -name "experiment*.json" | cut -d'/' -f5 | sort | uniq -c

# Interdependence results summary
cd interdependence-overcooked
python -c "
import pandas as pd
df = pd.read_csv('results/all_levels_results.csv')
print(df.groupby(['model', 'level'])['constructive'].agg(['count', 'mean', 'std']))
"
```

---

## Troubleshooting

### Issue: "No experiment logs found"
**Solution:** Check data directory structure:
```bash
ls -R Collab-Overcooked/src/data/
# Should show: <model>/<task>/experiment_*.json
```

### Issue: "ModuleNotFoundError: No module named 'collab_log_parser'"
**Solution:** Update submodule:
```bash
cd overcooked-research
git submodule update --remote interdependence-overcooked
```

### Issue: Merge fails with "KeyError: 'episode_id'"
**Solution:** Check CSV column names:
```bash
head -1 interdependence-overcooked/results/all_levels_results.csv
head -1 Collab-Overcooked/src/eval_result/statistics_data.csv
```

### Issue: API rate limits
**Solution:** Add delays between experiments:
- Modify `run_multi_model_experiments.py` line 169: `time.sleep(5)`  # increase from 2

---

## Expected Outcomes (from your proposal)

✓ **Finding 1:** Benchmark metrics and structural interdependence only partially overlap
- Evidence: Correlation analysis should show r < 0.5 for some metric pairs

✓ **Finding 2:** Some agents complete tasks efficiently while barely depending on each other
- Evidence: `solo_success.csv` should contain episodes with score ≥ 80% but CI density < 0.3

✓ **Finding 3:** Task complexity affects collaboration patterns
- Evidence: `complexity_analysis.png` should show increasing CI density from Level 1 → Level 3

---

## Timeline Checklist

- [ ] **Week 1:** Run baseline GPT-4o (✅ Done!)
- [ ] **Week 2:** Run Claude-3.5 and Llama experiments
- [ ] **Week 3:** Compute Collab evaluation metrics (TES/IC/RC)
- [ ] **Week 4:** Run interdependence analysis on all data
- [ ] **Week 5:** Merge metrics, run correlation analysis, identify case studies
- [ ] **Week 6:** Manual case study analysis, write report, create presentation

---

## Next Immediate Steps

1. **Run Collab-Overcooked evaluation on your existing GPT-4o data:**
   ```bash
   cd Collab-Overcooked/src
   python evaluation.py --test_mode fix_task --model gpt-4o --order boiled_egg
   # ... repeat for all tasks in results/all_levels_results.csv ...
   python organize_result.py
   ```

2. **Test merge pipeline:**
   ```bash
   cd ../analysis_tools
   python merge_metrics.py \
       --interdependence ../interdependence-overcooked/results/all_levels_results.csv \
       --collab ../Collab-Overcooked/src/eval_result/statistics_data.csv \
       --output ../results/analysis_results/merged_metrics.csv
   ```

3. **Generate first visualizations:**
   ```bash
   python correlation_analysis.py \
       --data ../results/analysis_results/merged_metrics.csv \
       --output ../results/analysis_results/correlations/
   ```

Good luck with your project! 🚀
