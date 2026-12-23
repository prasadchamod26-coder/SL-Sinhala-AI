# SL Sinhala AI — Independent Core

## Current stage: 0.2.0-core

This repository contains an independent Python core. It does not call a hosted
AI model, model API, or third-party inference endpoint.

### Implemented foundation
- SQLite persistent memory for observations, goals, tasks, decisions and approval requests.
- Local deterministic goal decomposition into five reviewable stages.
- A small orchestration loop that records observations and creates plans.
- Fail-closed action policy. External side effects are not executed.
- Unit tests for planning and persistence.

### Honest capability boundary
This is **not yet a trained Sinhala language model**. The planner uses explicit
rules and templates. It cannot yet understand arbitrary Sinhala text with
human-level language comprehension, learn model weights, browse the internet,
run code autonomously, or earn money. Saved memories are persistent records,
not neural training.

### Next development stages
1. Build a curated Sinhala text corpus with source, licence, quality and privacy metadata.
2. Implement tokenizer experiments and dataset validation.
3. Build a small model-training pipeline and measurable Sinhala evaluation set.
4. Add a local inference runtime only after a model passes evaluation.
5. Add research and software tools inside a sandbox with human approval for all
   external actions.

### Run
```bash
python main.py
python -m unittest discover -s tests -v
```

### Commands
- `status` — show core status.
- `සැලසුම්: [ඉලක්කය]` — create and save a five-stage goal plan.
- Any other message is saved as an observation.
