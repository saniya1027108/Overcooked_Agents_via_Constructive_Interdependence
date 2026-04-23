# Git Push Guide for College Server

## Complete Git Commands to Push and Clone

### Step 1: Check Current Status

```bash
cd /Users/saniyamulla/Documents/ASU-Sem2/Planning\ learning\ methods\ in\ AI/Project/Overcooked/overcooked-research/Collab-Overcooked

# Check what files will be included
git status

# Check current branch
git branch
```

### Step 2: Create .gitignore (if not exists)

```bash
# Create/update .gitignore to exclude large files
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
*.pyc

# Virtual environments
venv/
venv_heterogeneous/
.venv/
env/
ENV/

# Models (too large for git)
models/
*.bin
*.safetensors
*.gguf

# Experiment data (can be large)
heterogeneous_data/
data/
eval_result/
results/
analysis_output/
heterogeneous_results/

# Temporary files
*.log
*.tmp
.DS_Store
*.swp
*.swo

# IDE
.vscode/
.idea/
*.iml

# Jupyter
.ipynb_checkpoints/
*.ipynb_checkpoints

# Colab upload package
collab_upload_*/
collab_overcooked_*.zip
EOF

echo "✓ .gitignore created"
```

### Step 3: Create New Branch and Add Files

```bash
# Create and switch to new branch
git checkout -b test_branch

# Add all necessary files
git add src/heterogeneous_main.py
git add src/heterogeneous_utils.py
git add src/collab/heterogeneous_modules.py
git add src/run_heterogeneous_experiments.py
git add src/analyze_probabilities.py

# Add setup and documentation
git add setup_heterogeneous.sh
git add vllm_server.sh
git add prepare_for_colab.sh
git add requirements_heterogeneous.txt

# Add documentation
git add HETEROGENEOUS_README.md
git add IMPLEMENTATION_SUMMARY.md
git add QUICK_START.md
git add COLAB_GUIDE.md
git add MACOS_SETUP.md
git add GIT_PUSH_GUIDE.md

# Add notebook
git add Heterogeneous_Experiments_Colab.ipynb
git add example_heterogeneous.py

# Add prompts if not already in repo
git add src/prompts/ 2>/dev/null || echo "prompts already tracked"

# Check what will be committed
git status
```

### Step 4: Commit and Push

```bash
# Commit all changes
git commit -m "Add heterogeneous LLM implementation

- Separate models for Agent 0 and Agent 1
- Log probability tracking per token
- Attention weight tracking (local models)
- Communication pattern analysis
- vLLM server integration
- Google Colab notebook
- Complete documentation and setup scripts
- Support for Qwen, Gemma, Llama models"

# Push to GitHub
git push -u origin test_branch
```

### Step 5: Verify Push

```bash
# Check remote branch exists
git branch -r

# View commit on GitHub
# Go to: https://github.com/YOUR_USERNAME/YOUR_REPO/tree/test_branch
```

---

## Cloning on College Server

### On College Server (Linux with GPU):

```bash
# Clone the repository
git clone -b test_branch https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO/overcooked-research/Collab-Overcooked

# Make scripts executable
chmod +x setup_heterogeneous.sh vllm_server.sh

# Run setup
./setup_heterogeneous.sh
source venv_heterogeneous/bin/activate

# Install vLLM
pip install vllm

# Download models (you'll need HuggingFace token)
huggingface-cli login
huggingface-cli download Qwen/Qwen2.5-7B-Instruct --local-dir models/Qwen2.5-7B-Instruct

# Start vLLM server (Terminal 1)
./vllm_server.sh Qwen/Qwen2.5-7B-Instruct 8000

# Run experiments (Terminal 2)
cd src
python run_heterogeneous_experiments.py \
    --level 1 \
    --episodes 5 \
    --models Qwen \
    --model_dirname "../models" \
    --server_api "http://localhost:8000/v1"
```

---

## Files That WILL Be Pushed

✅ **Code files** (~50 KB):
- `src/heterogeneous_*.py`
- `src/collab/heterogeneous_modules.py`
- `src/run_heterogeneous_experiments.py`
- `src/analyze_probabilities.py`

✅ **Scripts** (~10 KB):
- `setup_heterogeneous.sh`
- `vllm_server.sh`
- `prepare_for_colab.sh`

✅ **Documentation** (~100 KB):
- All README files
- Colab notebook

✅ **Prompts** (~50 KB):
- Recipe files
- Prompt templates

**Total**: ~200 KB (fast to push/clone)

---

## Files That WON'T Be Pushed (Excluded by .gitignore)

❌ **Models** (7-15 GB each):
- Download separately on each machine

❌ **Virtual environments** (500 MB):
- Recreate on each machine

❌ **Experiment data** (varies):
- Generate fresh or transfer separately

❌ **Python cache** (unnecessary):
- Auto-generated

---

## Transferring Large Files (Optional)

If you need to transfer models or results between machines:

### Option 1: Use rsync (if both machines accessible)

```bash
# From Mac to College Server
rsync -avz --progress models/ username@college-server:/path/to/project/models/
```

### Option 2: Use cloud storage

```bash
# Upload to Google Drive/Dropbox
# Then download on college server
```

### Option 3: Download directly on server

```bash
# Fastest - download directly where you'll use them
huggingface-cli download Qwen/Qwen2.5-7B-Instruct --local-dir models/Qwen2.5-7B-Instruct
```

---

## Troubleshooting

### Issue: .gitignore not working

```bash
# Clear git cache
git rm -r --cached .
git add .
git commit -m "Fix .gitignore"
```

### Issue: Files too large for GitHub

```bash
# Check file sizes
find . -type f -size +100M

# If you accidentally added large files:
git filter-branch --force --index-filter \
  'git rm --cached --ignore-unmatch path/to/large/file' \
  --prune-empty --tag-name-filter cat -- --all
```

### Issue: Need to add existing Collab-Overcooked files

```bash
# Add original Collab-Overcooked files if not tracked
cd /path/to/overcooked-research
git add Collab-Overcooked/src/collab/collab.py
git add Collab-Overcooked/src/collab/modules.py
git add Collab-Overcooked/src/collab/utils.py
git add Collab-Overcooked/src/utils.py
# etc...
```
