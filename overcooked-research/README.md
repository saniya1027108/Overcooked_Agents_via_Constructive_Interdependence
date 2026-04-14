# Overcooked Research: Multi-Agent Collaboration Analysis

This repository combines three research projects to analyze genuine collaboration in multi-agent systems using the Overcooked game environment.

## Project Structure

```
overcooked-research/
├── Collab-Overcooked/          # LLM multi-agent benchmark (EMNLP 2025)
├── coop-eval-user-study/       # Human-AI interdependence analysis
├── interdependence-overcooked/ # Symbolic interdependence analyzer
├── analysis_tools/             # Analysis scripts for your project
└── PROJECT_GUIDE.md           # Complete project implementation guide
```

## Quick Start

### 1. Setup
```bash
# Clone with submodules
git clone --recursive [your-repo-url]
cd overcooked-research

# Install dependencies
cd Collab-Overcooked
pip install -r requirements.txt
cd ../interdependence-overcooked
# (follow installation instructions)
```

### 2. Run Your First Experiment
```bash
# Set up API key
echo "your-openai-api-key" > Collab-Overcooked/src/openai_key.txt

# Run experiment
cd Collab-Overcooked/src
python main.py --order boiled_egg --gpt_model gpt-4o --episode 1

# Analyze interdependence
cd ../../interdependence-overcooked
python run_analysis.py \
    --log_dir ../Collab-Overcooked/src/data/ \
    --output results/test_results.csv
```

### 3. Complete Analysis Pipeline
```bash
cd analysis_tools

# Merge metrics
python merge_metrics.py \
    --interdependence ../interdependence-overcooked/results/all_levels_results.csv \
    --collab ../Collab-Overcooked/src/eval_result/statistics_data.csv \
    --output ../results/analysis_results/merged_metrics.csv

# Correlation analysis
python correlation_analysis.py \
    --data ../results/analysis_results/merged_metrics.csv \
    --output ../results/analysis_results/correlations/

# Find case studies
python case_study_finder.py \
    --data ../results/analysis_results/merged_metrics.csv \
    --output ../results/analysis_results/case_studies/

# Generate report figures
python generate_report_figures.py \
    --data ../results/analysis_results/merged_metrics.csv \
    --output ../results/report_figures/
```

## Current Project: Beyond Task Success

**Goal:** Evaluate whether LLM agents are genuinely collaborating or just completing tasks in parallel.

**Approach:** Combine Collab-Overcooked's process metrics (TES, IC, RC) with structural interdependence metrics (CI, AI, NCI).

**See:** [PROJECT_GUIDE.md](PROJECT_GUIDE.md) for complete implementation details.

## Key Metrics

### Collab-Overcooked Metrics
- **TES** (Task Execution Score): F1 score of agent actions
- **IC** (Initiate Collaboration): Communication attempts
- **RC** (Respond Collaboration): Communication responses

### Interdependence Metrics
- **CI** (Constructive Interdependence): Helpful handoffs
- **AI** (Accepted Interdependence): Handoff acceptance rate
- **NCI** (Non-Constructive Interdependence): Unhelpful interactions

## Analysis Tools

| Script | Purpose |
|--------|---------|
| `merge_metrics.py` | Combine Collab + Interdependence metrics |
| `correlation_analysis.py` | Compute correlations, generate heatmaps |
| `case_study_finder.py` | Identify high-TES, low-CI episodes |
| `generate_report_figures.py` | Create publication-quality figures |
| `run_multi_model_experiments.py` | Run experiments across multiple LLMs |

## Research Questions

1. **Do TES/IC/RC correlate with CI density?**  
   → Answer using correlation analysis

2. **Can agents achieve high TES without genuine collaboration?**  
   → Answer using case study identification (solo_success.csv)

3. **Does task complexity affect collaboration patterns?**  
   → Answer using complexity_analysis.png

## Documentation

- **[PROJECT_GUIDE.md](PROJECT_GUIDE.md)** - Complete implementation guide
- **[Collab-Overcooked/README.md](Collab-Overcooked/README.md)** - LLM benchmark details
- **[interdependence-overcooked/docs/](interdependence-overcooked/docs/)** - Interdependence analysis docs

## References

1. Sun et al. (2025) - Collab-Overcooked: Benchmarking LLMs as Collaborative Agents
2. Biswas et al. (2026) - Who is Helping Whom? Interdependencies in Human-AI Teaming
3. Carroll et al. (2019) - On the Utility of Learning about Humans for Human-AI Coordination

## License

See individual submodule repositories for licensing information.

## Contact

For questions about this analysis framework, see PROJECT_GUIDE.md or open an issue.
