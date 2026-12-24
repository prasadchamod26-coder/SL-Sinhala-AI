# SL Sinhala AI — Independent Core

## Current stage: 1.6.6-core

## Permanent mission
Build an independent, human-owned Sinhala AI that progressively develops Sinhala language understanding, reasoning, planning, memory and verifiable self-improvement. A core deadline is to enable the AI to identify, create and deliver a lawful, ethical product or service and begin earning revenue through its own capabilities within 12 months of project start. The business and its assets remain human-owned. Human approval is mandatory for payments, contracts, public statements/deployments and external commitments. Revenue generation is a capability goal, not permission for unrestricted autonomous action.

The initial goal seed now explicitly records this 12-month revenue objective. Existing SQLite databases receive newly introduced mission goals idempotently: existing user goals are preserved and seeded goals are not duplicated.

## Implemented
- SQLite persistent memory, goals, tasks, decisions and approval queue.
- Bounded public-page research intake: explicit HTTPS host allowlist, DNS private-address blocking, robots.txt checks, redirects rejected before following, no link crawling, size/type limits, and provenance/hash records. Research manifests require a named human reviewer and timezone-aware rights/privacy review timestamps; fetched extracts remain untrusted and are never automatically admitted to training. Redirect responses are rejected by the HTTP handler before a destination request is made.
- Local deterministic goal decomposition and fail-closed policy.
- Sinhala corpus intake and validation pipeline with mandatory rights evidence, privacy rationale and quality review.
- Curated Sinhala source discovery catalog with licence/use restrictions and modality filters, including the official Sinhala Wikipedia dump as a CC BY-SA candidate; discovery never marks rights as verified or sources as training-ready.
- Wikimedia human-review worksheet generator records dump/checksum, page-level rights, privacy, attribution and intended-use checks; it is blank by default and refuses overwrites. A strict completeness validator checks reviewer identity/role, timezone-aware review date, dump hash, evidence for every checklist item, and page/revision-level records. Passing it only yields a recommendation pending independent approval; rights, privacy and training flags remain false.
- Source metadata verification checks canonical licence profiles, commercial-use consistency, HTTPS evidence URL syntax and required restrictions. It is not a legal determination and never approves rights, privacy or training eligibility.\n- Source-specific licence review worksheets cover licence/version, copyright/database rights, commercial use, derivatives, attribution, share-alike, redistribution, model-training/TDM, third-party material and provenance. Completeness validation only recommends independent approval; it never verifies rights or enables training.
- Dataset export writes a SHA-256 integrity manifest for the source and all three splits; a verifier checks fixed split filenames, hashes and record counts. Learning cycles verify this manifest before training and fail closed on tampering. The manifest provides integrity checking, not a digital signature or proof of source authenticity.
- Explicit human-reviewed research-to-corpus bridge; web extracts cannot enter training until content review, approved licence, quality score, rights evidence and privacy review are supplied.
- Experimental Sinhala word-level skip-gram embeddings with negative sampling, validation/test co-occurrence metrics, unknown-word coverage reporting and nearest-neighbor inspection. These are distributional vectors, not verified semantic understanding.\n- NFC-normalized Sinhala grapheme-cluster tokenizer baseline (combining marks, virama conjuncts and joiners kept together), with explicit legacy Unicode-codepoint mode; bigram and GRU evaluation report held-out unknown-token rates. Corpus splits are deterministic and approximately proportional, with all three partitions populated whenever at least three valid unique records exist.
- Read-only Python AST inventory, heuristic risk checks, dependency graph, function call graph and limited data-flow hints.
- Evidence-backed diagnostic cases and deterministic repair plans.
- Candidate patch bundle packaging: validates explicitly supplied full-file source, computes SHA-256 base/candidate hashes, creates unified diffs and provides a human review checklist.
- Narrow mutable-default repair drafting template: creates a candidate snapshot for one simple literal list/dict/set default, preserving function docstrings, without writing or executing source; human review remains mandatory.
- Human-review proposals, repair plans and candidate bundles can be stored in the SQLite approval queue.
- Read-only candidate snapshot validation and human-labelled pull-request test workflow.
- Idempotent mission-goal seeding for both new and existing local databases, including the 12-month AI revenue objective.

## Honest capability boundary
The 12-month revenue objective is currently recorded as a persistent goal; it is not an implemented autonomous business capability. The AI does not yet independently discover customers, create and deliver commercial products, collect payments or earn revenue. Any future commercial actions must follow the human-approval policy.

The bigram and GRU models are early next-character prediction experiments, not production conversational LLMs. The skip-gram word-vector model learns statistical co-occurrence patterns from nearby words; nearest neighbors are hypotheses from distribution, not definitions, verified semantic understanding or reasoning. It requires a sufficiently large, diverse, rights-cleared Sinhala corpus to become useful. No model has been trained on a real user Sinhala corpus yet. The tokenizer now groups common Sinhala grapheme sequences (combining marks, virama conjuncts and joiners) but is a practical baseline, not a complete UAX #29 implementation or a subword tokenizer. Training/evaluation records tokenizer mode and held-out unknown-token rate so vocabulary coverage problems are visible rather than hidden behind UNK tokens.

Diagnostics and repair plans are static, rule-based aids. They do not prove a root cause or understand program intent. The code graph and data-flow analysis are best-effort AST heuristics with known limitations. A lack of findings does not prove safety.

The candidate patch bundle tool packages complete candidate source and never applies it. The limited mutable-default drafting template is a deterministic source transformation, not semantic AI reasoning: it only supports one literal list/dict/set default in a function, preserves a leading docstring, refuses ambiguous cases, and warns that explicitly passing None changes behavior. Drafts are syntax-checked and packaged for review; they do not change project files, execute candidate code, merge branches or deploy anything. Human review remains mandatory.

## Commands
    python main.py inspect-code
    python main.py diagnose-code
    python main.py plan-repairs
    python main.py plan-repairs --queue
    python main.py draft-repair app/example.py --line 12
    python main.py package-candidate candidate.json
    python main.py package-candidate candidate.json --output reports/candidate-bundle.json
    python main.py package-candidate candidate.json --queue
    python main.py validate-candidate candidate.json
    python main.py discover-sources --commercial-only --output reports/sinhala-sources.json
    python main.py prepare-wikimedia-review --output reports/wikimedia-sinhala-review.json
    python main.py validate-wikimedia-review reports/wikimedia-sinhala-review.json --output reports/wikimedia-review-validation.json
    python main.py prepare-licence-review openslr-slr52-sinhala --output reports/openslr-rights-review.json
    python main.py validate-licence-review reports/openslr-rights-review.json --output reports/openslr-rights-validation.json
    python main.py verify-sources
    python main.py verify-sources --input reports/sinhala-sources.json --output reports/source-verification.json
    python main.py import-reviewed-research data/web-research/research_records.jsonl data/reviewed-corpus.jsonl
    python main.py build-tokenizer data/prepared/train.jsonl --tokenizer-type unicode_grapheme
    python main.py train-model --tokenizer-type unicode_grapheme
    python main.py train-neural --tokenizer-type unicode_grapheme
    python main.py train-word-embeddings --data-dir data/prepared
    python main.py word-neighbors සිංහල --model-dir data/word-embeddings
    python -m unittest discover -s tests -v

Candidate input format:
    {
      "files": {
        "app/example.py": "complete proposed Python source here"
      }
    }

The target must already exist and be inside the Python source allowlist. Candidate content is a full-file replacement snapshot, not a partial diff. Review the generated unified diff and base hash before any human-approved PR process.

## Next stages
1. Discover Sinhala data sources, independently verify usage rights and privacy, then explicitly approve each research extract before corpus import.
2. Train and evaluate a Sinhala language model on real, permitted data; compare held-out evaluation results rather than synthetic smoke tests.
3. Build a bounded capability loop that can research opportunities, prepare deliverables and request approval before external or financial actions.
4. Develop and validate a first commercial service/product workflow against real customer demand; do not claim revenue until payment is verified.

## Run tests
    python -m unittest discover -s tests -v
