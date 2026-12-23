# Sinhala Corpus Intake

Do not commit private, copyrighted, or unreviewed material. Public accessibility
does not imply permission to use text for model training.

Each JSONL line must contain:
- `id`: unique stable ID
- `text`: Sinhala text, at least 20 characters
- `source`: source URL or clear origin description
- `license`: `public_domain`, `cc0`, `cc-by`, `cc-by-sa`, `owned`, or `permission_granted`
- `language`: `si-LK`
- `quality_score`: human-reviewed value from 0.7 to 1.0
- `privacy_review`: `true` only after personal/sensitive information is removed or authorized

Keep evidence of source rights and permission. Never include passwords, private
messages, contact lists, medical records, or other personal/sensitive data.

Run:
```bash
python main.py validate-corpus path/to/input.jsonl
python main.py prepare-corpus path/to/input.jsonl --output-dir data/prepared
```

Preparation fails closed: any validation error prevents all split files being
written. Normalized duplicate text is removed. Splits are deterministic 80/10/10.
This prepares data; it does not train model weights.
