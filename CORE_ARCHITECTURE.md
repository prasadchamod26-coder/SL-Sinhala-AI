# SL Sinhala AI — Independent Core

## Current stage: 0.7.0-core

No hosted AI model, model API, or third-party inference endpoint is used.

### Implemented
- SQLite persistent memory, goals, tasks, decisions and approval queue.
- Local deterministic goal decomposition and fail-closed policy.
- Sinhala corpus intake with Unicode normalization, licence checks, privacy review,
  deduplication, deterministic splits and validation report.
- Unicode-codepoint tokenizer with vocabulary persistence and encode/decode.
- Statistical character-bigram baseline with held-out perplexity metrics.
- Optional PyTorch character-level GRU model with embedding, recurrent layer,
  training loop, gradient clipping, saved checkpoint, held-out metrics, and local prompt continuation generation.
- Read-only Python code inspector using the standard-library AST parser. It inventories
  allowlisted source files, imports, classes, functions, line ranges and syntax errors.
- Standard-library tests plus an optional PyTorch smoke test for training and generation.

### Honest capability boundary
The bigram and GRU models are early next-character prediction experiments, not
production conversational LLMs. They do not yet provide reliable semantic
understanding, instruction following, factual knowledge or safe dialogue.
The tokenizer uses Unicode code points, not full grapheme clusters or subwords.
No model has been trained on a real user corpus yet. No hosted inference,
unreviewed scraping or autonomous code execution is enabled.
The code inspector performs static syntax/structure analysis only: it does not
understand program intent, run inspected code, repair files or approve changes.

### Dataset safeguards
Public accessibility is not permission to train. Each record must identify its
source and approved rights basis, be marked si-LK, meet a human quality threshold,
and pass privacy review. Training requires non-empty train, validation and test
JSONL splits. Tiny test datasets validate code only, not language quality.

### Code inspection
    python main.py inspect-code
    python main.py inspect-code --root . --output reports/code-inspection.json

Only main.py and Python files under app/, config/ and tests/ are inspected.
The report is read-only. Generated or modified code is not executed.

### Next stages
1. Assemble a lawful, human-reviewed Sinhala corpus with provenance.
2. Improve Sinhala segmentation beyond Unicode code points.
3. Train larger models only when lawful data and suitable compute are available.
4. Evaluate generation quality, memorization, bias and safety before inference.
5. Add reviewable code-change proposals, isolated tests and explicit human approval.

### Run
    python -m unittest discover -s tests -v
    pip install -r requirements-ml.txt
    python -m unittest discover -s tests -p test_neural_model.py -v
    python main.py validate-corpus path/to/input.jsonl
    python main.py prepare-corpus path/to/input.jsonl --output-dir data/prepared
    python main.py train-model --data-dir data/prepared --output-dir data/model
    python main.py train-neural --data-dir data/prepared --output-dir data/neural-model
    python main.py generate-neural --model-dir data/neural-model --prompt "සිංහල"
