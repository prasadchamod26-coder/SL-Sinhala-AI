# SL Sinhala AI — Independent Core

## Current stage: 0.3.0-core

No hosted AI model, model API, or third-party inference endpoint is used.

### Implemented
- SQLite persistent memory for observations, goals, tasks, decisions and approvals.
- Local deterministic goal decomposition and orchestration.
- Fail-closed policy: external side effects are not executed.
- Sinhala corpus intake with Unicode NFC normalization, schema checks, approved
  licence allowlist, human quality threshold, privacy review, deduplication,
  deterministic train/validation/test splits, and validation report.
- Automated unit tests in GitHub Actions.

### Honest capability boundary
This is not a trained Sinhala language model. Planning uses explicit rules.
Corpus preparation does not train model weights. There is no web scraping,
hosted inference, or autonomous code execution.

### Dataset safeguards
Public accessibility is not permission to train. Each record must identify its
source and approved rights basis, be marked `si-LK`, meet a human quality
threshold, and pass privacy review. Any validation error prevents export.

### Next stages
1. Assemble a lawful, human-reviewed Sinhala corpus with provenance.
2. Evaluate tokenizer approaches and build tokenizer tests.
3. Build a small model-training pipeline with measurable train/validation/test metrics.
4. Add local inference only after Sinhala quality and safety evaluation.
5. Add sandboxed research/build tools with human approval for external actions.

### Run
```bash
python main.py
python -m unittest discover -s tests -v
python main.py validate-corpus path/to/input.jsonl
python main.py prepare-corpus path/to/input.jsonl --output-dir data/prepared
```
