# Heterogeneous LLM Implementation Summary

## What Was Implemented

### 1. Core Modifications

#### `heterogeneous_main.py`
- **Purpose**: Main experiment script supporting different models for each agent
- **Key Features**:
  - Separate model specification for Agent 0 (Chef) and Agent 1 (Assistant)
  - Saves logs with model pairing information
  - Tracks per-agent statistics with model labels

#### `collab/heterogeneous_modules.py`
- **Purpose**: Enhanced Module class with probability and attention tracking
- **Key Features**:
  - **vLLM Integration**: Query models via vLLM server API with `logprobs` parameter
  - **Local Model Support**: Direct HuggingFace Transformers integration for attention weights
  - **Log Probability Tracking**:
    - Captures log probability for each generated token
    - Stores top 5 alternative tokens with their probabilities
    - Enables confidence analysis
  - **Attention Weight Tracking** (local models only):
    - Extracts attention weights averaged across layers/heads
    - Per-token attention distribution
  - **Model Format Support**:
    - Qwen chat template
    - Gemma chat template
    - Llama 3.1 chat template

#### `heterogeneous_utils.py`
- **Purpose**: Utility functions for creating heterogeneous agents
- **Key Features**:
  - `make_heterogeneous_agent()`: Factory function for agent creation
  - `HeterogeneousLLMAgent`: Extended LLMAgent class with tracking
  - `combine_statistic_dict_heterogeneous()`: Merges statistics from both agents

### 2. Experiment Automation

#### `run_heterogeneous_experiments.py`
- **Purpose**: Batch runner for all model combinations
- **Key Features**:
  - Runs full experimental matrix (3×3 = 9 combinations)
  - Supports all three complexity levels
  - Automatic retry and error handling
  - Progress tracking and intermediate results saving
  - Generates CSV summaries

### 3. Analysis Tools

#### `analyze_probabilities.py`
- **Purpose**: Extract insights from experiment logs
- **Key Features**:
  - **Token Confidence Analysis**: Average probability by model
  - **Communication Pattern Analysis**: Heatmap of communication frequency
  - **Uncertainty by Action**: Which actions have highest uncertainty
  - **Visualization**: Plots and heatmaps
  - **CSV Exports**: Structured data for further analysis

### 4. Setup and Infrastructure

#### `setup_heterogeneous.sh`
- Automated environment setup
- Dependency installation
- Virtual environment creation

#### `vllm_server.sh`
- Easy vLLM server launch
- Configurable port and memory settings
- Supports multiple models on different ports

## Key Technical Details

### Log Probability Tracking

**Data Structure**:
```python
{
    "token": "pickup",              # Generated token
    "logprob": -0.023,              # Log probability
    "top_logprobs": [               # Top 5 alternatives
        {"token": "pickup", "logprob": -0.023},
        {"token": "wait", "logprob": -3.891},
        {"token": "check", "logprob": -4.231},
        # ... up to 5 tokens
    ]
}
```

**Capture Points**:
- Every token during action generation
- Every token during communication
- Stored per-agent, per-timestep

**Analysis Metrics**:
- **Confidence**: `exp(logprob)` for top token
- **Entropy**: Measure of uncertainty across alternatives
- **Rank shifts**: When second-choice becomes first-choice

### Attention Weight Tracking (Local Models)

**Data Structure**:
```python
attention_weights = [
    [0.12, 0.34, 0.08, ...],  # Token 1 attention over context
    [0.09, 0.31, 0.15, ...],  # Token 2 attention over context
    # ... one array per generated token
]
```

**Capture Method**:
- Extracted from `model.generate(..., output_attentions=True)`
- Averaged across all layers and attention heads
- Each row = one generated token's attention distribution

**Use Cases**:
- Which context parts influence decisions
- Do agents attend to recipe vs state?
- Attention to teammate's previous actions

### Communication Tracking

**Metrics Captured**:
```python
{
    "communication_calls": 3,        # Total communication attempts
    "num_turns": 7,                  # Total dialogue turns
    "turn": [                        # Individual utterances
        "Can you pick up an egg?",
        "OK, I'll get it.",
        # ...
    ],
    "token": [245, 198, ...],       # Token counts per utterance
    "log_probs": [...],              # Probabilities for each utterance
    "attention_weights": [...]       # Attention during communication
}
```

## How It Works

### Experiment Flow

```
1. Start vLLM Server(s)
   ↓
2. Run Experiment Script
   ├─ Create Agent 0 with Model A
   ├─ Create Agent 1 with Model B
   ├─ Initialize Overcooked Environment
   └─ For each timestep:
      ├─ Agent 0 queries Model A
      │  ├─ Capture log probs
      │  ├─ Capture attention (if local)
      │  └─ Generate action
      ├─ Agent 1 queries Model B
      │  ├─ Capture log probs
      │  ├─ Capture attention (if local)
      │  └─ Generate action
      ├─ Execute joint action
      └─ Save statistics
   ↓
3. Save JSON Log
   ↓
4. Analyze Results
   ├─ Extract log probabilities
   ├─ Extract communication patterns
   ├─ Generate visualizations
   └─ Create summary report
```

### Model Query Process (vLLM)

```python
# 1. Format messages
messages = [
    {"role": "system", "content": "You are a Chef..."},
    {"role": "user", "content": "Current state: ..."}
]

# 2. Query vLLM with logprobs
response = client.chat.completions.create(
    model="Qwen/Qwen2.5-7B-Instruct",
    messages=messages,
    logprobs=True,         # KEY: Enable probability tracking
    top_logprobs=5,        # Get top 5 alternatives
)

# 3. Extract probabilities
for token_logprob in response.choices[0].logprobs.content:
    log_probs.append({
        "token": token_logprob.token,
        "logprob": token_logprob.logprob,
        "top_logprobs": token_logprob.top_logprobs
    })
```

## File Modifications Summary

| File | Type | Purpose |
|------|------|---------|
| `heterogeneous_main.py` | New | Main experiment script |
| `collab/heterogeneous_modules.py` | New | Enhanced module with tracking |
| `heterogeneous_utils.py` | New | Utility functions |
| `run_heterogeneous_experiments.py` | New | Batch experiment runner |
| `analyze_probabilities.py` | New | Analysis script |
| `setup_heterogeneous.sh` | New | Setup automation |
| `vllm_server.sh` | New | Server launcher |
| `example_heterogeneous.py` | New | Quick start example |
| `requirements_heterogeneous.txt` | New | Dependencies |
| `HETEROGENEOUS_README.md` | New | Comprehensive docs |

**No modifications to original Collab-Overcooked files** - All changes are additive.

## Research Questions Addressable

### 1. Do Heterogeneous Pairs Communicate More?

**Hypothesis**: Different model families require more explicit communication.

**Measurement**:
```python
# Compare communication frequency
homogeneous = data[(data['model0'] == data['model1'])]
heterogeneous = data[(data['model0'] != data['model1'])]

print(f"Homogeneous avg: {homogeneous['num_turns'].mean()}")
print(f"Heterogeneous avg: {heterogeneous['num_turns'].mean()}")
```

### 2. Does Confidence Predict Success?

**Hypothesis**: Higher token confidence correlates with task success.

**Measurement**:
```python
# Correlation between confidence and score
df['avg_confidence'] = df['log_probs'].apply(
    lambda x: np.exp(np.mean([t['logprob'] for t in x]))
)
correlation = df[['avg_confidence', 'total_score']].corr()
```

### 3. Which Actions Are Hardest?

**Hypothesis**: Complex actions (e.g., `fill_dish_with_food`) have higher uncertainty.

**Measurement**:
```python
# Group by action type
uncertainty_by_action = df.groupby('action_type').agg({
    'log_prob': ['mean', 'std'],
    'entropy': 'mean'
})
```

### 4. Model-Specific Communication Patterns

**Hypothesis**: Some models initiate communication more than others.

**Measurement**:
```python
# Who initiates?
comm_initiation = df.groupby(['agent_model', 'agent_id']).agg({
    'communication_calls': 'sum'
})
```

## Expected Outputs

### Per-Episode JSON Log

```json
{
    "agent_models": {
        "agent_0": "Qwen/Qwen2.5-7B-Instruct",
        "agent_1": "google/gemma-2-9b-it"
    },
    "total_score": 20,
    "total_timestamp": [0, 1, 2, ..., 45],
    "content": [
        {
            "timestamp": 0,
            "statistical_data": {
                "communication": [
                    {
                        "call": 1,
                        "turn": ["Can you get an egg?"],
                        "token": [245],
                        "log_probs": [
                            [{"token": "Can", "logprob": -0.05}, ...]
                        ]
                    },
                    { /* Agent 1 */ }
                ]
            },
            "content": {
                "generation_details": [
                    [
                        {
                            "timestamp": 0,
                            "action": "check_recipe()",
                            "log_probs": [...],
                            "attention_weights": [...],
                            "finish_reason": "stop"
                        }
                    ],
                    [ /* Agent 1 */ ]
                ]
            }
        },
        { /* Timestep 1 */ },
        { /* Timestep 2 */ },
        ...
    ]
}
```

### Analysis CSVs

**`log_probabilities.csv`**:
```csv
episode_id,agent_id,agent_model,timestamp,action,token,log_prob,rank
ep_0,0,Qwen/Qwen2.5-7B-Instruct,0,check_recipe(),check,-0.023,1
ep_0,0,Qwen/Qwen2.5-7B-Instruct,0,check_recipe(),pickup,-3.891,2
...
```

**`communication_patterns.csv`**:
```csv
episode_id,agent0_model,agent1_model,agent_id,timestamp,communication_calls,num_turns
ep_0,Qwen/Qwen2.5-7B-Instruct,google/gemma-2-9b-it,0,0,1,2
...
```

## Performance Characteristics

### vLLM Mode (Recommended)
- **Speed**: Fast (~2-5 seconds per action)
- **Memory**: Moderate (depends on model size)
- **Log Probs**: ✅ Yes
- **Attention**: ❌ No (not exposed via API)

### Local Model Mode
- **Speed**: Slower (~10-30 seconds per action)
- **Memory**: High (full model in GPU memory)
- **Log Probs**: ✅ Yes
- **Attention**: ✅ Yes

### Estimated Runtime

**Per Episode** (Level 1, vLLM):
- ~45 timesteps × 2 agents × 3 seconds = ~4-5 minutes

**Full Experiment** (1 level, 9 combinations, 5 tasks, 5 episodes):
- 9 × 5 × 5 = 225 episodes
- 225 × 5 minutes = **~18.75 hours**

**Optimization**: Run 3 models in parallel on different GPUs:
- 18.75 hours / 3 = **~6.25 hours per level**

## Future Extensions

1. **Additional Models**:
   - Add DeepSeek, Yi, Mistral support
   - Easy to extend in `_format_messages_to_prompt()`

2. **Real-time Analysis**:
   - Dashboard showing live probability/attention
   - Alert when confidence drops below threshold

3. **Active Learning**:
   - Use uncertainty to guide when to communicate
   - "If confidence < 0.5, ask teammate for help"

4. **Ablation Studies**:
   - Remove communication ability
   - Force homogeneous vs heterogeneous comparison

## Troubleshooting Reference

| Issue | Solution |
|-------|----------|
| No log probs captured | Ensure vLLM ≥ 0.2.7, check `logprobs=True` |
| Attention weights missing | Use local models (`use_vllm=False`) |
| Out of memory | Reduce `max_model_len`, use smaller models |
| Server connection error | Check vLLM server running: `curl http://localhost:8000/v1/models` |
| Import errors | Run `setup_heterogeneous.sh` |

## Citation

Original Collab-Overcooked:
```bibtex
@inproceedings{sun2025collab,
  title={Collab-Overcooked: Benchmarking and Evaluating Large Language Models as Collaborative Agents},
  author={Sun, Haochen and others},
  booktitle={EMNLP},
  year={2025}
}
```

## Contact

For implementation questions:
- Check `HETEROGENEOUS_README.md` for detailed instructions
- Review example in `example_heterogeneous.py`
- Examine logs in `heterogeneous_data/` for debugging

---

**Total Implementation**: 
- **9 new files** (~2,500 lines of code)
- **0 modifications** to original files
- **Fully backward compatible**

Ready to run experiments! 🚀
