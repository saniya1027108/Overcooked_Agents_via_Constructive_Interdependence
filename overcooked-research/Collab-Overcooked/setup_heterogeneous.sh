#!/bin/bash

# Setup script for Heterogeneous LLM Experiments
# This script sets up the environment for running heterogeneous agent experiments

set -e  # Exit on error

echo "========================================="
echo "Heterogeneous LLM Experiment Setup"
echo "========================================="

# Detect OS
OS="$(uname -s)"
case "${OS}" in
    Darwin*)    echo "Platform: macOS";;
    Linux*)     echo "Platform: Linux";;
    *)          echo "Platform: ${OS}";;
esac
echo ""

# Check Python version
echo "Checking Python version..."
# macOS compatible version extraction (using sed instead of grep -P)
python_version=$(python3 --version 2>&1 | sed -E 's/Python ([0-9]+\.[0-9]+).*/\1/')
required_version="3.8"
if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "Error: Python 3.8+ required (found $python_version)"
    exit 1
fi
echo "✓ Python $python_version"

# Create virtual environment if it doesn't exist
if [ ! -d "venv_heterogeneous" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv_heterogeneous
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv_heterogeneous/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip --quiet

# Install dependencies
echo "Installing dependencies..."

# Core dependencies
echo "  - Installing PyTorch (CPU version)..."
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu --quiet

echo "  - Installing transformers and accelerate..."
pip install transformers accelerate --quiet

echo "  - Installing OpenAI and tiktoken..."
pip install openai tiktoken --quiet

echo "  - Installing data science packages..."
pip install pandas numpy scipy matplotlib seaborn --quiet

echo "  - Installing utilities..."
pip install rich tqdm --quiet

# Overcooked dependencies (from parent requirements)
if [ -f "../requirements.txt" ]; then
    echo "  - Installing Overcooked dependencies..."
    pip install -r ../requirements.txt --quiet
fi

echo "✓ Dependencies installed"

# Download models (optional - comment out if using vLLM server)
# echo "Downloading models..."
# python3 download_models.py

echo ""
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Start vLLM server (see vllm_server.sh)"
echo "2. Run experiments:"
echo "   python src/run_heterogeneous_experiments.py --level all --episodes 5"
echo ""
echo "To activate environment later:"
echo "   source venv_heterogeneous/bin/activate"
echo ""
