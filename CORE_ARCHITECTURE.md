# SL Sinhala AI — Independent Core

## Current stage: 1.3.0-core

No hosted AI model, model API, or third-party inference endpoint is used.

### Implemented
- SQLite persistent memory, goals, tasks, decisions and approval queue.
- Local deterministic goal decomposition and fail-closed policy.
- Sinhala corpus intake and validation pipeline with provenance and privacy gates.
- Unicode-codepoint tokenizer baseline, character-bigram model and optional GRU next-character experiment.
- Read-only Python AST inventory, heuristic risk checks, dependency graph, function call graph and limited data-flow hints.
- Evidence-backed diagnostic cases with priority, source location, confidence, related functions and recommended manual checks.
- Human-review proposals stored in the SQLite approval queue.
- Read-only candidate snapshot validation and human-labelled pull-request test workflow.

### Honest capability boundary
The bigram and GRU models are early next-character prediction experiments, not production conversational LLMs. No model has been trained on a real user Sinhala corpus yet. The tokenizer uses Unicode code points rather than full grapheme or subword segmentation.

Diagnostics correlate static signals; they do not prove a root cause, understand program intent, or establish that a reported issue is exploitable. The code graph and data-flow analysis are best-effort AST heuristics with known limitations around dynamic dispatch, aliases, containers, return values, interprocedural flow and sanitizers. A lack of findings does not prove safety.

Diagnosis is read-only. It does not generate or apply patches, execute inspected code, or run candidate tests. Every code change still requires human approval and a separate review/test process.

### Commands
    python main.py inspect-code
    python main.py diagnose-code
    python main.py diagnose-code --output reports/diagnostics.json
    python main.py review-code

`diagnose-code` emits prioritized evidence-backed diagnostic cases. `review-code` stores those cases as human-review proposals in the approval queue. Neither command modifies source files or executes inspected code.

### Next stages
1. Improve diagnostic accuracy with additional tests and carefully scoped static rules.
2. Build a repair-planning engine that proposes testable steps without applying changes.
3. Create candidate patch drafts for explicit human review.
4. Strengthen isolated candidate testing and recovery procedures.
5. Assemble a lawful, human-reviewed Sinhala corpus with provenance.
6. Improve tokenization and train/evaluate larger models when lawful data and compute are available.

### Run
    python -m unittest discover -s tests -v
