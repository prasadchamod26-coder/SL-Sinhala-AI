# Sinhala Corpus Intake

This folder documents the dataset format. Do not commit private, copyrighted,
or unreviewed material here. The actual corpus is kept out of Git until each
record's rights and privacy status have been checked.

## JSONL record format

Each line is one JSON object with all fields:

- `id`: unique stable record ID.
- `text`: Sinhala text, at least 20 characters.
- `source`: origin URL or a clear description of the source.
- `license`: one of `public_domain`, `cc0`, `cc-by`, `cc-by-sa`,
  `owned`, or `permission_granted`.
- `language`: `si-LK`.
- `quality_score`: human-reviewed score from 0.7 to 1.0.
- `privacy_review`: must be `true`, confirming personal data has been removed
  or its use has been explicitly authorized.

A source being publicly accessible does **not** mean it is licensed for AI
training. Keep evidence of permission/licence outside the text record too.
Never add passwords, contact lists, private messages, medical records, or
other personal/sensitive information.

## Prepare and validate

```bash
python main.py validate-corpus path/to/input.jsonl
python main.py prepare-corpus path/to/input.jsonl --output-dir data/prepared
```

Preparation is fail-closed: if any record has a validation error, no train,
validation, or test split is written. Duplicate normalized text is removed.
Splits are deterministic (80% / 10% / 10%) to make runs reproducible.

## Important

The pipeline prepares data; it does not train a model. The initial corpus must
be gathered lawfully and reviewed by a human. Do not treat generated or
unverified text as ground truth.
