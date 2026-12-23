# SL Sinhala AI — Independent Core

## Current stage: 1.6.2-core

No hosted AI model, model API, or third-party inference endpoint is used.

### Implemented
- SQLite persistent memory, goals, tasks, decisions and approval queue.
- Local deterministic goal decomposition and fail-closed policy.
- Sinhala corpus intake and validation pipeline with provenance and privacy gates.
- Unicode-codepoint tokenizer baseline, character-bigram model and optional GRU next-character experiment.
- Read-only Python AST inventory, heuristic risk checks, dependency graph, function call graph and limited data-flow hints.
- Evidence-backed diagnostic cases and deterministic repair plans.
- Candidate patch bundle packaging: validates explicitly supplied full-file source, computes SHA-256 base/candidate hashes, creates unified diffs and provides a human review checklist.
- Narrow mutable-default repair drafting template: creates a candidate snapshot for one simple literal list/dict/set default, preserving function docstrings, without writing or executing source; human review remains mandatory.
- Human-review proposals, repair plans and candidate bundles can be stored in the SQLite approval queue.
- Read-only candidate snapshot validation and human-labelled pull-request test workflow.

### Honest capability boundary
The bigram and GRU models are early next-character prediction experiments, not production conversational LLMs. No model has been trained on a real user Sinhala corpus yet. The tokenizer uses Unicode code points rather than full grapheme or subword segmentation.

Diagnostics and repair plans are static, rule-based aids. They do not prove a root cause or understand program intent. The code graph and data-flow analysis are best-effort AST heuristics with known limitations. A lack of findings does not prove safety.

The candidate patch bundle tool packages complete candidate source and never applies it. The limited mutable-default drafting template is a deterministic source transformation, not semantic AI reasoning: it only supports one literal list/dict/set default in a function, preserves a leading docstring, refuses ambiguous cases, and warns that explicitly passing None changes behavior. Drafts are syntax-checked and packaged for review; they do not change project files, execute candidate code, merge branches or deploy anything. Human review remains mandatory.

### Commands
    python main.py inspect-code
    python main.py diagnose-code
    python main.py plan-repairs
    python main.py plan-repairs --queue
    python main.py draft-repair app/example.py --line 12
    python main.py package-candidate candidate.json
    python main.py package-candidate candidate.json --output reports/candidate-bundle.json
    python main.py package-candidate candidate.json --queue
    python main.py validate-candidate candidate.json
    python -m unittest discover -s tests -v

Candidate input format:
    {
      "files": {
        "app/example.py": "complete proposed Python source here"
      }
    }

The target must already exist and be inside the Python source allowlist. Candidate content is a full-file replacement snapshot, not a partial diff. Review the generated unified diff and base hash before any human-approved PR process.

### Next stages
1. Add narrowly scoped, test-backed source transformation templates for specific confirmed issue classes.
2. Create a branch/PR workflow that only runs after explicit human approval.
3. Strengthen candidate testing, rollback and integrity checks. (The 1.6.2 integrity verifier rechecks allowlisted paths, syntax, hashes, diffs and safety flags.)
4. Assemble a lawful, human-reviewed Sinhala corpus and train/evaluate larger models when data and compute are available.

### Run tests
    python -m unittest discover -s tests -v
