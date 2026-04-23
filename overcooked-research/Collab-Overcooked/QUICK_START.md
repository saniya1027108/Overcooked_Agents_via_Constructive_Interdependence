# Quick Start Guide - Heterogeneous LLM Experiments

## 5-Minute Setup

### 1. Install Dependencies (First Time Only)

```bash
cd /path/to/Collab-Overcooked
./setup_heterogeneous.sh
source venv_heterogeneous/bin/activate
pip install vllm
```

### 2. Download Models (First Time Only)

```bash
# Login to HuggingFace
huggingface-cli login

# Download models (pick the ones you need)
huggingface-cli download Qwen/Qwen2.5-7B-Instruct --local-dir models/Qwen2.5-7B-Instruct
huggingface-cli download google/gemma-2-9b-it --local-dir models/gemma-2-9b-it
huggingface-cli download meta-llama/Meta-Llama-3.1-8B-Instruct --local-dir models/Meta-Llama-3.1-8B-Instruct
```

### 3. Start vLLM Server

```bash
# Terminal 1: Start server
./vllm_server.sh Qwen/Qwen2.5-7B-Instruct 8000

# Wait for: "Application startup complete"
# Test: curl http://localhost:8000/v1/models
```

### 4. Run Your First Experiment

```bash
# Terminal 2: Run experiment
cd src
python heterogeneous_main.py \
    --p0_model "Qwen/Qwen2.5-7B-Instruct" \
    --p1_model "Qwen/Qwen2.5-7B-Instruct" \
    --order "boiled_egg" \
    --episode 1 \
    --model_dirname "../models" \
    --local_server_api "http://localhost:8000/v1"
```

Expected output: JSON log in `heterogeneous_data/`

### 5. Run Full Experimental Matrix

```bash
# Run all 9 combinations for Level 1
python run_heterogeneous_experiments.py \
    --level 1 \
    --episodes 5 \
    --models Qwen Gemma Llama \
    --model_dirname "../models" \
    --server_api "http://localhost:8000/v1"
```

### 6. Analyze Results

```bash
python analyze_probabilities.py \
    --log_dir "../heterogeneous_data" \
    --output_dir "../analysis_output"

# Check outputs:
ls ../analysis_output/
```

---

## Common Commands

### Run Single Combination

```bash
python src/heterogeneous_main.py \
    --p0_model "Qwen/Qwen2.5-7B-Instruct" \
    --p1_model "google/gemma-2-9b-it" \
    --order "boiled_egg" \
    --episode 5
```

### Run All Levels

```bash
python src/run_heterogeneous_experiments.py --level all --episodes 5
```

### Check vLLM Server Status

```bash
curl http://localhost:8000/v1/models
```

### View Experiment Logs

```bash
# Find latest log
ls -lt heterogeneous_data/*/*/*.json | head -1

# View with pretty print
python -m json.tool heterogeneous_data/Qwen_vs_Gemma/boiled_egg/experiment_*.json | less
```

---

## Experimental Matrix

Your 3×3 table from the image:

```
           Agent 1 (Assistant)
         Qwen    Gemma   Llama
Agent 0  ┌───────────────────┐
(Chef) Q │ Q-Q    Q-G    Q-L │  → 3 experiments
       G │ G-Q    G-G    G-L │  → 3 experiments
       L │ L-Q    L-G    L-L │  → 3 experiments
         └───────────────────┘
```

**Per Level**: 9 combinations × 5 tasks × 5 episodes = **225 episodes**

---

## File Locations

| What | Where |
|------|-------|
| Experiment code | `src/heterogeneous_main.py` |
| Batch runner | `src/run_heterogeneous_experiments.py` |
| Analysis script | `src/analyze_probabilities.py` |
| Raw logs | `heterogeneous_data/` |
| Analysis outputs | `analysis_output/` |
| Documentation | `HETEROGENEOUS_README.md` |

---

## Quick Debug

### Server won't start
```bash
# Check GPU
nvidia-smi

# Try lower memory
./vllm_server.sh Qwen/Qwen2.5-7B-Instruct 8000 0.7
```

### Experiment fails
```bash
# Check server connection
curl http://localhost:8000/v1/models

# Check logs
tail -f heterogeneous_data/*/experiment_*.json

# Run example
python example_heterogeneous.py
```

### No log probabilities
```bash
# Check vLLM version
pip show vllm  # Need ≥ 0.2.7

# Check code
grep "logprobs=True" src/collab/heterogeneous_modules.py
```

---

## Expected Runtime

| Task | Time Estimate |
|------|--------------|
| Single episode (Level 1) | ~5 minutes |
| Full Level 1 (225 episodes) | ~18 hours |
| All 3 levels (675 episodes) | ~56 hours |

**With 3 GPUs in parallel**: ~18 hours total

---

## Analysis Outputs

After running `analyze_probabilities.py`:

```
analysis_output/
├── log_probabilities.csv           # Token-level data
├── communication_patterns.csv      # Communication frequency
├── confidence_summary.csv          # Average confidence by model
├── uncertainty_by_action.csv       # Uncertainty per action type
├── token_confidence_by_model.png   # Violin plot
├── communication_heatmap.png       # 3×3 heatmap
└── analysis_report.txt             # Text summary
```

---

## Research Questions

### 1. Do different models communicate more?

```bash
# Look at communication_heatmap.png
# Compare diagonal (same model) vs off-diagonal (different models)
```

### 2. Which model is most confident?

```bash
# Look at confidence_summary.csv
# Higher average probability = more confident
```

### 3. Which actions are hardest?

```bash
# Look at uncertainty_by_action.csv
# Lower confidence = harder action
```

---

## Next Steps

1. ✅ Run baseline (Q-Q, G-G, L-L) for Level 1
2. ✅ Run heterogeneous pairs (Q-G, Q-L, G-L, etc.)
3. ✅ Analyze communication patterns
4. ✅ Compare to your interdependence metrics
5. ✅ Write up findings!

---

## Pro Tips

- Run overnight for best results
- Use `tmux` to keep servers running
- Save intermediate results (`--results_dir`)
- Check GPU memory with `nvidia-smi`

---

## Help

- Full docs: `HETEROGENEOUS_README.md`
- Implementation details: `IMPLEMENTATION_SUMMARY.md`
- Issues: Check vLLM server logs

---

Good luck! 🚀
