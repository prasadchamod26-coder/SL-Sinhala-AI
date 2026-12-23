# SL Sinhala AI — Independent Core

## Current stage: 1.0.0-core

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
- Read-only Python code inspector using the standard-library AST parser.
- Rule-based conversion of syntax/read errors into persistent, human-reviewable
  improvement proposals in the existing SQLite approval queue.
- Read-only candidate snapshot validation: strict path allowlist, existing-file checks,
  file/count/size limits and Python AST syntax validation; passing candidates enter
  the human approval queue without being applied or executed.
- Standard-library tests plus an optional PyTorch smoke test for training and generation.

### Honest capability boundary
The bigram and GRU models are early next-character prediction experiments, not
production conversational LLMs. They do not yet provide reliable semantic
understanding, instruction following, factual knowledge or safe dialogue.
The tokenizer uses Unicode code points, not full grapheme clusters or subwords.
No model has been trained on a real user corpus yet. No hosted inference,
unreviewed scraping or autonomous code execution is enabled.
The code inspector performs static syntax/structure analysis only. Improvement
proposals are generated from simple parser findings, not autonomous semantic
reasoning. No source file is changed by these workflows. Candidate validation is static syntax
checking only; it does not prove correctness, run tests against the candidate, or
provide a fully isolated execution sandbox. A separate pull-request workflow can run
unit tests on a human-labelled candidate branch with a read-only token, no repository
secrets, and a time limit. GitHub-hosted runners are ephemeral, but network egress is
not disabled; therefore this is a restricted CI test environment, not a perfect
hermetic sandbox.

### Code inspection and improvement review
    python main.py inspect-code
    python main.py review-code
    python main.py review-code --output reports/improvement-review.json

The review command scans allowlisted Python files and saves any syntax/read-error
proposals into SQLite approvals. It never applies a patch or runs inspected code.
Every proposal is marked as requiring human approval.

### Candidate code review
    python main.py validate-candidate path/to/candidate.json

The JSON input must contain a `files` object mapping existing allowlisted Python
paths to complete proposed file contents. Only syntactically valid candidates are
queued for human approval. The candidate is not applied or executed. Review and test
it separately before any human-approved branch change.

### Human-approved candidate test workflow

1. Create a separate branch for the candidate; never push unreviewed changes to `main`.
2. Open a pull request and inspect the complete diff.
3. Only after human review, add the `human-approved-for-testing` label.
4. The workflow runs the existing unit-test suite on an ephemeral GitHub-hosted runner.
5. Merge only after reviewing the result and explicitly deciding to accept the change.

The workflow has read-only repository permissions, does not receive repository secrets,
disables persisted checkout credentials, and has a 10-minute job limit. Network egress
is still available on GitHub-hosted runners, so only review trusted candidate code before
adding the label. Tests passing does not establish semantic correctness or language quality.

### Dataset safeguards
Public accessibility is not permission to train. Each record must identify its
source and approved rights basis, be marked si-LK, meet a human quality threshold,
and pass privacy review. Training requires non-empty train, validation and test
JSONL splits. Tiny test datasets validate code only, not language quality.

### Next stages
1. Assemble a lawful, human-reviewed Sinhala corpus with provenance.
2. Improve Sinhala segmentation beyond Unicode code points.
3. Train larger models only when lawful data and suitable compute are available.
4. Evaluate generation quality, memorization, bias and safety before inference.
5. Strengthen candidate isolation and require explicit human approval before any source edit.

### Run
    python -m unittest discover -s tests -v
    pip install -r requirements-ml.txt
    python -m unittest discover -s tests -p test_neural_model.py -v
    python main.py validate-corpus path/to/input.jsonl
    python main.py prepare-corpus path/to/input.jsonl --output-dir data/prepared
    python main.py train-model --data-dir data/prepared --output-dir data/model
    python main.py train-neural --data-dir data/prepared --output-dir data/neural-model
    python main.py generate-neural --model-dir data/neural-model --prompt "සිංහල"
