# SL Sinhala AI — Independent Core

## Current stage: 1.2.0-core

No hosted AI model, model API, or third-party inference endpoint is used.

### Implemented
- SQLite persistent memory, goals, tasks, decisions and approval queue.
- Local deterministic goal decomposition and fail-closed policy.
- Sinhala corpus intake with Unicode normalization, licence checks, privacy review, deduplication, deterministic splits and validation report.
- Unicode-codepoint tokenizer with vocabulary persistence and encode/decode.
- Statistical character-bigram baseline with held-out perplexity metrics.
- Optional PyTorch character-level GRU model with training loop, saved checkpoint, held-out metrics and local prompt continuation.
- Read-only Python AST inventory plus conservative heuristic checks for mutable defaults, broad exception handlers, dynamic execution, shell commands, pickle deserialization and possible hard-coded credentials.
- Best-effort module dependency graph, function call graph and simple intraprocedural external-input-to-sensitive-sink flow hints.
- Human-review proposals for parser errors and heuristic findings; proposals are stored in the SQLite approval queue.
- Read-only candidate snapshot validation with strict path allowlist, size limits and syntax checks.
- Standard-library tests and optional PyTorch smoke tests.

### Honest capability boundary
The bigram and GRU models are early next-character prediction experiments, not production conversational LLMs. They do not yet provide reliable semantic understanding, instruction following, factual knowledge or safe dialogue. The tokenizer uses Unicode code points, not full grapheme clusters or subwords. No model has been trained on a real user corpus yet.

The code inspector performs static syntax, structure, dependency-graph and heuristic pattern checks only. Its data-flow hints track selected external-input calls and simple assignments within a single function. Findings may be false positives or miss defects; they are not proof of vulnerabilities or logical bugs. Dynamic dispatch, aliases, containers, return-value propagation, interprocedural flow and sanitizer semantics are not modeled. It does not understand program intent, execute code, or automatically repair files. Secret-like values are never included in finding messages. Every proposed code change requires human approval.

Candidate validation is static syntax checking only; it does not prove correctness, run tests against the candidate, or provide a fully isolated execution sandbox. The separate pull-request workflow can run tests on a human-labelled candidate branch with a read-only token, no repository secrets, and a time limit. GitHub-hosted runners are ephemeral, but network egress is not disabled.

### Code inspection and improvement review
    python main.py inspect-code
    python main.py review-code
    python main.py review-code --output reports/improvement-review.json

Inspection output includes per-file heuristic findings, module dependency edges, function call edges and limited data-flow review hints. The review command queues syntax/read errors and heuristic findings for human review. It never applies a patch or runs inspected code.

### Candidate code review
    python main.py validate-candidate path/to/candidate.json

The JSON input must contain a `files` object mapping existing allowlisted Python paths to complete proposed file contents. Passing candidates are queued for human approval only.

### Human-approved candidate test workflow
1. Create a separate branch for the candidate; never push unreviewed changes to `main`.
2. Open a pull request and inspect the complete diff.
3. Only after human review, add the `human-approved-for-testing` label.
4. The workflow runs unit tests on an ephemeral GitHub-hosted runner.
5. Merge only after reviewing the result and explicitly deciding to accept the change.

The workflow has read-only repository permissions, no repository secrets, disabled persisted checkout credentials and a 10-minute job limit. Network egress remains available; review trusted candidate code before adding the label.

### Dataset safeguards
Public accessibility is not permission to train. Each record must identify its source and approved rights basis, be marked si-LK, meet a human quality threshold and pass privacy review. Training requires non-empty train, validation and test JSONL splits. Tiny test datasets validate code only, not language quality.

### Next stages
1. Extend static code analysis with richer interprocedural checks while preserving human review.
2. Assemble a lawful, human-reviewed Sinhala corpus with provenance.
3. Improve Sinhala segmentation beyond Unicode code points.
4. Train larger models only when lawful data and suitable compute are available.
5. Evaluate generation quality, memorization, bias and safety before inference.
6. Strengthen candidate isolation and require explicit human approval before any source edit.

### Run
    python -m unittest discover -s tests -v
    pip install -r requirements-ml.txt
    python -m unittest discover -s tests -p test_neural_model.py -v
    python main.py inspect-code
    python main.py review-code
    python main.py validate-corpus path/to/input.jsonl
    python main.py prepare-corpus path/to/input.jsonl --output-dir data/prepared
    python main.py train-model --data-dir data/prepared --output-dir data/model
    python main.py train-neural --data-dir data/prepared --output-dir data/neural-model
    python main.py generate-neural --model-dir data/neural-model --prompt "සිංහල"
