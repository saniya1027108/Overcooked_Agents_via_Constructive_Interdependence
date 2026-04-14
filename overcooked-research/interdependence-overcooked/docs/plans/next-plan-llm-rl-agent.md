# Plan: LLM-Based RL Methods for Upasna's Overcooked Environment

## Context

Upasna's `coop-eval-user-study` repo uses traditional RL agents (FCP, MEP, HSP, COLE) trained via PantheonRL/stable-baselines3 on 5 standard Overcooked-AI layouts. We want to explore replacing these with **LLM-based RL methods** — approaches where LLMs enhance the RL training process itself (not just LLM-as-agent inference).

## Landscape: Relevant LLM-Based RL Methods (2025–2026)

### 1. LLM Action Priors (ICLR 2025) — **Most directly applicable**
- **Paper**: [Efficient RL with Large Language Model Priors](https://arxiv.org/html/2410.07927v1)
- **How it works**: Treats LLM as a **prior action distribution**, integrates into RL via Bayesian inference (variational inference + direct posterior sampling). The LLM proposes suboptimal but reasonable actions, narrowing exploration space.
- **Results on Overcooked**: DQN-Prior reduces exploration to ~5 suboptimal actions. **90%+ reduction in required samples** vs vanilla DQN/PPO.
- **Fit with Upasna's repo**: Directly applicable — same Overcooked-AI env, same low-level action space. Could wrap FCP/MEP training with LLM priors.
- **Integration**: Add LLM prior to the stable-baselines3 PPO/DQN loop. At each state, query LLM for action distribution, use as prior in policy update.

### 2. LLM-Guided Reward Design for Cooperative MARL (2026, under review)
- **Paper**: [LLM Guided Incentive Aware Reward Design](https://arxiv.org/abs/2603.24324)
- **How it works**: LLM generates candidate **reward shaping programs** from environment instrumentation. Programs are constrained by a formal validity envelope, evaluated under a fixed MAPPO learner. Selection across generations depends on sparse task return.
- **Results on Overcooked**: Tested across **4 Overcooked-AI layouts**. Later search generations show higher returns and delivery counts, especially on layouts with interaction bottlenecks.
- **Fit with Upasna's repo**: Very strong fit — same environment, same layouts. Replace hand-crafted reward shaping with LLM-generated reward programs. Uses MAPPO which is compatible with PantheonRL.

### 3. LAMARL: LLM-Aided MARL (IEEE RA-L 2025)
- **Paper**: [LAMARL](https://arxiv.org/abs/2506.01538)
- **How it works**: Two modules — (1) LLM generates **prior policy + reward functions** automatically, (2) MARL trains using these as guidance. No manual reward tuning needed.
- **Results**: 185.9% sample efficiency improvement on cooperative tasks. Chain-of-Thought prompting improves LLM output quality by 28–67%.
- **Fit with Upasna's repo**: Good fit for cooperative Overcooked tasks. Would need to adapt the LLM prompts for Overcooked domain (currently tested on shape assembly).

### 4. MARTI Framework (ICLR 2026)
- **Paper/Code**: [TsinghuaC3I/MARTI](https://github.com/TsinghuaC3I/MARTI)
- **How it works**: Open-source framework for training LLM-based multi-agent systems with RL. Supports centralized interaction + distributed policy training, multi-turn async rollouts, debate/chain/mixture-of-agents workflows.
- **Fit**: More about LLM agents coordinating via RL — less about RL policy networks with LLM augmentation. Could be relevant if the goal is LLM agents that learn to coordinate.

### 5. ELLM (Exploration via Language Models)
- **How it works**: LLM generates **sub-goals** from textual state captions. Agent rewarded for achieving sub-goals via semantic similarity. Novelty bias rewards each sub-goal only once per episode.
- **Fit**: Could augment exploration in Overcooked by having the LLM suggest useful intermediate states (e.g., "put onion in pot", "pick up plate").

---

## Recommendation: Which to Try First

| Method | Effort | Overcooked-tested? | Impact |
|--------|--------|-------------------|--------|
| **LLM Action Priors** | Medium | Yes (ICLR 2025) | High — 90%+ sample reduction |
| **LLM Reward Design** | Medium | Yes (4 layouts) | High — auto reward shaping |
| **LAMARL** | High | No (shape assembly) | Medium — needs domain adaptation |
| **MARTI** | High | No | Lower — different paradigm |
| **ELLM** | Medium | No | Medium — exploration only |

**Recommended order**:
1. **LLM Action Priors** — already validated on Overcooked, directly plugs into Upasna's DQN/PPO training
2. **LLM Reward Design** — also Overcooked-validated, replaces manual reward engineering with MAPPO

---

## Integration Path with Upasna's Repo

### For LLM Action Priors:
1. Add an LLM query module that takes Overcooked state → text description → LLM → action distribution
2. Modify the PPO/DQN training loop in PantheonRL to incorporate the LLM prior via KL-regularized policy update
3. Train agents on the 5 standard layouts
4. Run interdependence analysis on resulting trajectories

### For LLM Reward Design:
1. Instrument Overcooked env to expose state features to LLM
2. LLM generates reward shaping code (Python functions)
3. Validate generated rewards against formal constraints
4. Train MAPPO agents with shaped rewards
5. Iterate: evaluate → LLM generates improved reward → retrain

### Common Requirements:
- OpenAI API key (or local LLM) for LLM queries during training
- Upasna's env stays unchanged — modifications are in the training loop only
- Python 3.7 compatibility (may need to use older openai SDK or HTTP calls)
- GPU for RL training (same as current FCP/MEP/HSP/COLE)

## Verification
1. Reproduce baseline FCP/MEP/HSP/COLE results on 1 layout
2. Add LLM priors to PPO, compare sample efficiency + final performance
3. Run interdependence analysis on LLM-RL agent trajectories
4. Compare interdependence patterns: traditional RL vs LLM-RL vs pure LLM agents
