#!/bin/bash

# vLLM Server Launch Script
# Launches a vLLM server for serving open-source models efficiently

set -e

# Configuration
MODEL_NAME=${1:-"Qwen/Qwen2.5-7B-Instruct"}
PORT=${2:-8000}
GPU_MEMORY_UTILIZATION=${3:-0.9}
MAX_MODEL_LEN=${4:-4096}

echo "========================================="
echo "Starting vLLM Server"
echo "========================================="
echo "Model: $MODEL_NAME"
echo "Port: $PORT"
echo "GPU Memory Utilization: $GPU_MEMORY_UTILIZATION"
echo "Max Model Length: $MAX_MODEL_LEN"
echo "========================================="

# Check if vLLM is installed
if ! python3 -c "import vllm" 2>/dev/null; then
    echo "vLLM not installed. Installing..."
    pip install vllm
fi

# Launch server
python3 -m vllm.entrypoints.openai.api_server \
    --model $MODEL_NAME \
    --port $PORT \
    --gpu-memory-utilization $GPU_MEMORY_UTILIZATION \
    --max-model-len $MAX_MODEL_LEN \
    --trust-remote-code \
    --dtype auto \
    --enable-prefix-caching

# Alternative: Use vLLM serve command (newer versions)
# vllm serve $MODEL_NAME \
#     --port $PORT \
#     --gpu-memory-utilization $GPU_MEMORY_UTILIZATION \
#     --max-model-len $MAX_MODEL_LEN \
#     --trust-remote-code

echo ""
echo "Server started at http://localhost:$PORT"
echo ""
echo "To test the server:"
echo "curl http://localhost:$PORT/v1/models"
echo ""
echo "To run experiments with this server:"
echo "python src/run_heterogeneous_experiments.py --server_api http://localhost:$PORT/v1"
