# macOS Setup Guide

## Quick Fix for the Setup Script

The original setup script used GNU grep features not available on macOS. This has been fixed!

## Step-by-Step Installation

### 1. Verify Python Version

```bash
python3 --version
# Should show Python 3.8 or higher
```

If you need to install/update Python:
```bash
# Using Homebrew
brew install python@3.11
```

### 2. Run the Fixed Setup Script

```bash
cd /path/to/Collab-Overcooked
./setup_heterogeneous.sh
```

This should now work without the `grep -P` error!

### 3. Activate Virtual Environment

```bash
source venv_heterogeneous/bin/activate
```

### 4. Install vLLM (Optional - if using GPU)

**Note**: vLLM doesn't officially support macOS for GPU inference. You have two options:

#### Option A: Use CPU-only (Slow, but works)
```bash
pip install vllm
```

#### Option B: Use Remote Server (Recommended)
If you have access to a Linux machine with GPU:
1. Install vLLM on the Linux machine
2. Run vLLM server there
3. Point your experiments to that server:
```bash
python heterogeneous_main.py \
    --local_server_api "http://remote-server:8000/v1"
```

#### Option C: Use HuggingFace Transformers Directly
Set `use_vllm=False` in the code to use local models:
```python
# In heterogeneous_modules.py
use_vllm=False  # Uses HuggingFace transformers instead
```

### 5. Download Models

```bash
# Install HuggingFace CLI
pip install huggingface-hub

# Login
huggingface-cli login

# Download models (choose what you need)
huggingface-cli download Qwen/Qwen2.5-7B-Instruct --local-dir models/Qwen2.5-7B-Instruct
```

### 6. Run Test Experiment

```bash
cd src

# Test with local models (no vLLM server needed)
python heterogeneous_main.py \
    --p0_model "Qwen/Qwen2.5-7B-Instruct" \
    --p1_model "Qwen/Qwen2.5-7B-Instruct" \
    --order "boiled_egg" \
    --episode 1 \
    --model_dirname "../models"
```

## macOS-Specific Notes

### Memory Requirements

- **M1/M2 Mac with 8GB RAM**: Can run 7B models, but will be slow
- **M1/M2 Mac with 16GB+ RAM**: Can run 7B models reasonably well
- **Intel Mac**: CPU-only inference will be very slow

### Performance Expectations

| Model Size | macOS (CPU) | macOS (M1/M2) | Linux (GPU) |
|------------|-------------|---------------|-------------|
| 7B models | 30-60s/token | 5-10s/token | 0.1-0.5s/token |
| 9B models | 40-80s/token | 8-15s/token | 0.2-0.8s/token |

**Recommendation**: For serious experiments, use a Linux machine with GPU or cloud GPU (Google Colab, RunPod, etc.)

## Alternative: Cloud Setup

### Option 1: Google Colab (Free GPU)

```python
# In Colab notebook
!git clone https://github.com/YourRepo/Collab-Overcooked.git
%cd Collab-Overcooked
!pip install vllm transformers

# Run experiments
!python src/heterogeneous_main.py ...
```

### Option 2: RunPod / Vast.ai (Cheap GPU Rental)

1. Rent a GPU instance ($0.20-0.50/hour)
2. SSH into instance
3. Clone repo and run setup
4. Run experiments
5. Download results

## Troubleshooting on macOS

### Issue: `grep: invalid option -- P`
**Fixed!** The script now uses `sed` instead of `grep -P`.

### Issue: vLLM installation fails
```bash
# vLLM doesn't fully support macOS
# Use transformers instead:
pip install transformers torch
```

### Issue: Out of memory
```bash
# Reduce model size or use CPU offloading
export PYTORCH_ENABLE_MPS_FALLBACK=1
```

### Issue: Slow inference
This is expected on macOS. Consider:
1. Using smaller models (7B instead of 9B)
2. Running on Linux/GPU
3. Using cloud services

## Quick Commands

```bash
# Check if setup worked
source venv_heterogeneous/bin/activate
python3 -c "import torch; print(torch.__version__)"

# Test model loading
python3 -c "from transformers import AutoTokenizer; print('Success!')"

# Run simple experiment
cd src
python heterogeneous_main.py \
    --p0_model "Qwen/Qwen2.5-7B-Instruct" \
    --p1_model "Qwen/Qwen2.5-7B-Instruct" \
    --order "boiled_egg" \
    --episode 1
```

## Need Help?

1. Check if Python 3.8+ is installed: `python3 --version`
2. Check if virtual environment is activated: `which python`
3. Check available memory: `vm_stat | grep free`
4. For GPU: Apple Silicon Macs can use MPS backend

## Summary

✅ **Works on macOS**: Environment setup, local model inference
❌ **Doesn't work well**: vLLM GPU acceleration
⚠️ **Slow but works**: CPU/MPS inference for experiments

**Best practice**: Set up environment on macOS, but run heavy experiments on Linux/GPU.
