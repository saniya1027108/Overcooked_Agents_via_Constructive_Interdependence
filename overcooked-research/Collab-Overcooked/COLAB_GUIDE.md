# Google Colab Setup Guide

## Overview

Using Google Colab is **the best option** for running heterogeneous experiments if you're on macOS. Colab provides free GPU access (NVIDIA T4) which is much faster than CPU inference.

## What You Need to Transfer

### Option 1: Minimal Transfer (Recommended)

Only upload the essential files - I've created a notebook that handles most of the setup.

**Upload to Colab**:
1. `Heterogeneous_Experiments_Colab.ipynb` (the notebook I just created)
2. `src/` folder with these files:
   - `heterogeneous_main.py`
   - `heterogeneous_utils.py`
   - `run_heterogeneous_experiments.py`
   - `analyze_probabilities.py`
   - `utils.py`
   - `time_step.py`
   - `collab/` subfolder:
     - `heterogeneous_modules.py`
     - `collab.py`
     - `modules.py`
     - `utils.py`
     - `web_util.py`
   - `prompts/` folder (entire folder with all recipe files)

### Option 2: Upload Entire Codebase

If you want everything:

**Create a ZIP file**:
```bash
cd /Users/saniyamulla/Documents/ASU-Sem2/Planning\ learning\ methods\ in\ AI/Project/Overcooked/overcooked-research/Collab-Overcooked

# Create ZIP excluding large files
zip -r collab_overcooked.zip \
    src/ \
    prompts/ \
    requirements_heterogeneous.txt \
    -x "*.pyc" -x "__pycache__/*" -x ".git/*" -x "venv*/*" -x "models/*"
```

Upload `collab_overcooked.zip` to Colab and extract it.

### Option 3: Use GitHub (Best for Ongoing Work)

```bash
# Push your code to GitHub (from Mac)
cd /Users/saniyamulla/Documents/ASU-Sem2/Planning\ learning\ methods\ in\ AI/Project/Overcooked/overcooked-research

git add Collab-Overcooked/src/heterogeneous_*
git add Collab-Overcooked/src/collab/heterogeneous_modules.py
git commit -m "Add heterogeneous LLM implementation"
git push

# Then in Colab:
!git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
```

## Step-by-Step Colab Setup

### 1. Open the Notebook in Colab

**Method A**: Upload the notebook
1. Go to https://colab.research.google.com
2. Click "Upload" tab
3. Upload `Heterogeneous_Experiments_Colab.ipynb`

**Method B**: Create from Google Drive
1. Upload notebook to your Google Drive
2. Right-click → Open with → Google Colaboratory

### 2. Set Runtime to GPU

1. Click "Runtime" menu → "Change runtime type"
2. Select "T4 GPU" (free tier)
3. Click "Save"

### 3. Run Setup Cells (Steps 1-4 in notebook)

Execute these cells in order:
- ✅ Check GPU
- ✅ Install dependencies
- ✅ Upload/clone code
- ✅ Mount Google Drive
- ✅ Download models

**Note**: Downloading models takes ~10-15 minutes (one-time)

### 4. Start vLLM Server (Step 5)

The notebook will start vLLM in the background. Wait for:
```
✓ vLLM server is ready!
```

### 5. Run Experiments (Step 6)

Start with a test:
```python
!python src/heterogeneous_main.py \
    --p0_model "Qwen/Qwen2.5-7B-Instruct" \
    --p1_model "Qwen/Qwen2.5-7B-Instruct" \
    --order "boiled_egg" \
    --episode 1
```

### 6. Save Results to Google Drive (Step 8)

**Critical**: Colab sessions expire after 12 hours!

The notebook auto-saves results to your Google Drive every time you run the save cell.

## File Structure in Colab

After setup, your Colab environment will look like:

```
/content/
├── src/
│   ├── heterogeneous_main.py
│   ├── heterogeneous_utils.py
│   ├── run_heterogeneous_experiments.py
│   ├── analyze_probabilities.py
│   └── collab/
│       ├── heterogeneous_modules.py
│       └── ...
├── prompts/
│   ├── recipe/
│   └── gpt/
├── models/
│   ├── Qwen2.5-7B-Instruct/
│   ├── gemma-2-9b-it/
│   └── Meta-Llama-3.1-8B-Instruct/
├── heterogeneous_data/        # Experiment logs
├── analysis_output/            # Analysis results
└── drive/
    └── MyDrive/
        └── Overcooked_Results/  # Backup on your Drive
```

## Running Experiments

### Quick Test (5 minutes)

```python
!python src/heterogeneous_main.py \
    --p0_model "Qwen/Qwen2.5-7B-Instruct" \
    --p1_model "Qwen/Qwen2.5-7B-Instruct" \
    --order "boiled_egg" \
    --episode 1 \
    --model_dirname "models" \
    --local_server_api "http://localhost:8000/v1"
```

### Single Model Pair, Multiple Tasks (~2 hours)

```python
!python src/run_heterogeneous_experiments.py \
    --level 1 \
    --episodes 5 \
    --models Qwen \
    --model_dirname "models" \
    --server_api "http://localhost:8000/v1"
```

This runs: Qwen-Qwen on all 5 Level 1 tasks × 5 episodes = 25 experiments

### Full Experimental Matrix (18+ hours - needs multiple sessions)

**Session 1** (Qwen combinations):
```python
# Run Q-Q, Q-G, Q-L
!python src/run_heterogeneous_experiments.py \
    --level 1 \
    --episodes 5 \
    --models Qwen Gemma \
    --model_dirname "models"
```

Save to Drive, then disconnect.

**Session 2** (Gemma combinations):
```python
# Continue with G-G, G-L
# Similar command...
```

**Session 3** (Llama combinations):
```python
# Continue with L-L
# Similar command...
```

## Handling Colab's 12-Hour Limit

### Strategy 1: Run in Batches

Divide your 9 model combinations into 3 sessions:

| Session | Combinations | Time | Save to Drive |
|---------|--------------|------|---------------|
| 1 | Q-Q, Q-G, Q-L | ~6 hours | ✅ |
| 2 | G-Q, G-G, G-L | ~6 hours | ✅ |
| 3 | L-Q, L-G, L-L | ~6 hours | ✅ |

### Strategy 2: Checkpoint and Resume

Modify the experiment runner to skip completed experiments:

```python
# In run_heterogeneous_experiments.py
checkpoint_file = f"{results_dir}/completed_{task}_{model0}_{model1}.txt"
if os.path.exists(checkpoint_file):
    print(f"Skipping (already done): {task} with {model0} vs {model1}")
    continue
```

### Strategy 3: Upgrade to Colab Pro

**Colab Pro** ($10/month):
- 24-hour sessions (instead of 12)
- Better GPUs (A100, V100)
- Priority access

**Worth it if**: You want to run all 675 episodes (3 levels) without interruption.

## Monitoring Progress

### In Colab Notebook

```python
# Check experiment logs
!ls -lh heterogeneous_data/*/

# View latest experiment
!tail heterogeneous_data/Qwen_vs_Qwen/boiled_egg/experiment_*.json

# Check how many completed
!find heterogeneous_data -name "experiment*.json" | wc -l
```

### From Google Drive (on your Mac)

Open Google Drive in browser and check:
```
My Drive/Overcooked_Results/run_YYYYMMDD_HHMMSS/heterogeneous_data/
```

## Performance Comparison

| Hardware | Speed per Episode | Full Matrix (225 episodes) |
|----------|------------------|---------------------------|
| MacBook (M2 CPU) | ~30-60 min | ~12-18 days 😱 |
| Colab T4 GPU | ~5 min | ~18 hours ✅ |
| Colab A100 GPU (Pro) | ~2 min | ~7 hours ✅✅ |

**Recommendation**: Use Colab for all heavy experiments!

## Downloading Results Back to Mac

### Method 1: Google Drive (Automatic)

Results are auto-saved to Google Drive. On your Mac:

1. Open Google Drive in Finder (if you have Drive installed)
2. Navigate to `Overcooked_Results/run_YYYYMMDD/`
3. Copy to your local project folder

### Method 2: Download from Colab

```python
# In Colab notebook
from google.colab import files

!zip -r results.zip heterogeneous_data analysis_output
files.download('results.zip')
```

### Method 3: Use `gdown` on Mac

```bash
# Install gdown
pip install gdown

# Get shareable link from Google Drive, then:
gdown https://drive.google.com/uc?id=YOUR_FILE_ID
```

## Troubleshooting

### Issue: "No GPU available"

**Solution**: 
- Runtime → Change runtime type → T4 GPU
- If T4 unavailable, try again later (peak usage times)
- Consider Colab Pro

### Issue: "Session timed out"

**Solution**:
- Colab disconnects after ~90 min idle
- Keep browser tab open
- Install browser extension to auto-click (not recommended by Google)
- Upgrade to Colab Pro

### Issue: "Out of memory"

**Solution**:
```python
# Reduce GPU memory usage in vLLM server
--gpu-memory-utilization 0.7  # instead of 0.9

# Or use smaller models (7B instead of 9B)
```

### Issue: "Server won't start"

**Solution**:
```python
# Check if port is busy
!lsof -i :8000

# Kill existing process
!kill -9 $(lsof -t -i:8000)

# Restart server
```

### Issue: "Model download fails"

**Solution**:
```python
# You may need approval for Gemma/Llama
# 1. Go to HuggingFace model page
# 2. Request access
# 3. Wait for approval email (usually < 1 day)
# 4. Try downloading again
```

## Cost Analysis

### Free Colab

- **Cost**: $0
- **GPU time**: ~100 hours/month
- **Session**: 12 hours max
- **Good for**: Testing, small experiments

### Colab Pro

- **Cost**: $10/month
- **GPU time**: ~unlimited (fair use)
- **Session**: 24 hours max
- **Good for**: Full experimental runs

### Alternative: RunPod/Vast.ai

- **Cost**: ~$0.20-0.50/hour (only when running)
- **GPU**: Better GPUs available
- **Session**: Unlimited
- **Good for**: Very large experiments

## Summary

### ✅ What Works on Colab

- vLLM server with GPU acceleration
- Log probability tracking
- All model combinations
- Auto-save to Google Drive

### ❌ What Doesn't Work

- Attention weight tracking via vLLM (API limitation)
  - **Workaround**: Use local models with `use_vllm=False` (much slower)
- Sessions > 12 hours (free tier)
  - **Workaround**: Use Colab Pro or run in batches

### 🎯 Recommended Workflow

1. **Setup**: Upload notebook + code (one-time, 15 min)
2. **Test**: Run single experiment (5 min)
3. **Batch Run**: Run one model pair (2 hours)
4. **Save**: Copy to Google Drive (automatic)
5. **Repeat**: Next session, next model pair
6. **Analyze**: Run analysis after all data collected

---

## Quick Start Summary

```bash
# On Mac: Create ZIP
cd Collab-Overcooked
zip -r code.zip src/ prompts/

# Upload to Colab:
# 1. Upload Heterogeneous_Experiments_Colab.ipynb
# 2. Upload code.zip
# 3. Set runtime to T4 GPU
# 4. Run all cells in notebook
# 5. Wait for results (2-6 hours per batch)
# 6. Results auto-save to Google Drive
# 7. Download from Drive to Mac
```

**Total time to first results**: ~30 minutes (including model download)

**Good luck! 🚀**
