# SL Sinhala AI — Independent Core

## Current stage: 0.5.0-core

No hosted AI model, model API, or third-party inference endpoint is used.

### Implemented
- SQLite persistent memory for observations, goals, tasks, decisions and approvals.
- Local deterministic goal decomposition and orchestration.
- Fail-closed policy: external side effects are not executed.
- Sinhala corpus intake with Unicode NFC normalization, schema checks, approved
  licence allowlist, human quality threshold, privacy review, deduplication,
  deterministic train/validation/test splits, and validation report.
- Deterministic Sinhala Unicode-codepoint tokenizer with reserved token IDs,
  vocabulary persistence, encode/decode, and unknown-token handling.
- Transparent character-level bigram language-model training baseline with
  saved model weights/counts and validation/test negative log-likelihood and
  perplexity metrics.
- Automated unit tests in GitHub Actions.

### Honest capability boundary
The current language model is a statistical character-bigram baseline, not a
neural network and not a conversational LLM. It learns next-character
frequencies from the training split; it does not understand meaning or follow
instructions. The tokenizer uses Unicode code points, not full grapheme
clusters or subword units. No model has been trained on a real user corpus yet.
There is no hosted inference, web scraping, or autonomous code execution.

### Dataset safeguards
Public accessibility is not permission to train. Each record must identify its
source and approved rights basis, be marked `si-LK`, meet a human quality
threshold, and pass privacy review. Any validation error prevents export.
The model pipeline requires separate train, validation, and test JSONL splits.

### Next stages
1. Assemble a lawful, human-reviewed Sinhala corpus with provenance.
2. Evaluate tokenizer alternatives and improve Sinhala segmentation.
3. Replace the statistical baseline with a small neural language model and
   compare held-out metrics against this baseline.
4. Add local inference only after Sinhala quality and safety evaluation.
5. Add sandboxed research/build tools with human approval for external actions.

### Run
```bash
python -m unittest discover -s tests -v
python main.py validate-corpus path/to/input.jsonl
python main.py prepare-corpus path/to/input.jsonl --output-dir data/prepared
python main.py train-model --data-dir data/prepared --output-dir data/model
```
