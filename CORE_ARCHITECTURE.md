# SL Sinhala AI — Independent Core

## Current stage: 0.3.0-core

This repository contains an independent Python core. It does not call a hosted
AI model, model API, or third-party inference endpoint.

### Implemented foundation
- SQLite persistent memory for observations, goals, tasks, decisions and approvals.
- Local deterministic goal decomposition into five reviewable stages.
- A local orchestration loop for observations and goal planning.
- Fail-closed policy: external side effects are not executed.
- Sinhala corpus intake: Unicode normalization, schema checks, licence allowlist,
  human quality threshold, privacy review, duplicate removal and stable splits.
- Automated unit tests in GitHub Actions.

### Honest capability boundary
This is **not yet a trained Sinhala language model**. The planner uses explicit
rules and templates. The corpus pipeline prepares data but does not train model
weights. No web scraping, hosted inference, autonomous code execution, or
automatic external actions are enabled.

### Dataset safeguards
Every record must identify its source and an approved licence/permission class,
be marked `si-LK`, pass a human quality threshold, and have privacy review
affirmed. Public accessibility alone is not permission to train. Preparation
fails closed and writes no split files if any validation errors exist.

### Next development stages
1. Assemble a lawful, human-reviewed Sinhala corpus with provenance.
2. Evaluate tokenization approaches and build tokenizer tests.
3. Build a small model-training pipeline with train/validation/test metrics.
4. Add local inference only after a model passes Sinhala quality and safety tests.
5. Add research and software tools in a sandbox with human approval for external actions.

### Run
```bash
python main.py
python -m unittest discover -s tests -v
python main.py validate-corpus path/to/input.jsonl
python main.py prepare-corpus path/to/input.jsonl --output-dir data/prepared
```
