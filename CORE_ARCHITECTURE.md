# SL Sinhala AI — Independent Core

## Current stage: 1.4.0-core

No hosted AI model, model API, or third-party inference endpoint is used.

### Implemented
- SQLite persistent memory, goals, tasks, decisions and approval queue.
- Local deterministic goal decomposition and fail-closed policy.
- Sinhala corpus intake and validation pipeline with provenance and privacy gates.
- Unicode-codepoint tokenizer baseline, character-bigram model and optional GRU next-character experiment.
- Read-only Python AST inventory, heuristic risk checks, dependency graph, function call graph and limited data-flow hints.
- Evidence-backed diagnostic cases with priority, source location, confidence, related functions and recommended manual checks.
- Deterministic repair plans linked to diagnostic evidence, suggested tests and explicit risk controls.
- Human-review proposals and repair plans can be stored in the SQLite approval queue.
- Read-only candidate snapshot validation and human-labelled pull-request test workflow.

### Honest capability boundary
The bigram and GRU models are early next-character prediction experiments, not production conversational LLMs. No model has been trained on a real user Sinhala corpus yet. The tokenizer uses Unicode code points rather than full grapheme or subword segmentation.

Diagnostics and repair plans correlate static signals; they do not prove a root cause, understand program intent, or establish that a reported issue is exploitable. The code graph and data-flow analysis are best-effort AST heuristics with known limitations around dynamic dispatch, aliases, containers, return values, interprocedural flow and sanitizers. A lack of findings does not prove safety.

Repair planning is deterministic and rule-based. It produces investigation steps and suggested tests, not verified fixes or generated patches. It does not modify source files, execute candidate code, or run tests. Every code change requires human review and approval.

### Commands
    python main.py inspect-code
    python main.py diagnose-code
    python main.py diagnose-code --output reports/diagnostics.json
    python main.py plan-repairs
    python main.py plan-repairs --output reports/repair-plans.json
    python main.py plan-repairs --queue
    python main.py review-code

`diagnose-code` emits prioritized evidence-backed diagnostic cases. `plan-repairs` creates deterministic investigation plans and suggested tests. Add `--queue` only when you want those plans stored in the human approval queue. Neither command modifies source code or executes inspected code.

### Next stages
1. Improve diagnostic accuracy with additional tests and carefully scoped static rules.
2. Generate candidate patch drafts for explicit human review.
3. Strengthen isolated candidate testing and recovery procedures.
4. Assemble a lawful, human-reviewed Sinhala corpus with provenance.
5. Improve tokenization and train/evaluate larger models when lawful data and compute are available.

### Run
    python -m unittest discover -s tests -v
