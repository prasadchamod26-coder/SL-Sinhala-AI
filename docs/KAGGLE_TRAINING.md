# Kaggle training

A small Sinhala GPT (about 14 million parameters) is trained from scratch on a free Kaggle GPU.
GitHub Actions starts a run three times a week. Each run continues from the last checkpoint.

## One-time setup
1. Create a Kaggle account and verify your phone number (needed for GPU and internet).
2. Kaggle, Settings, API: create a new token.
3. GitHub repository, Settings, Secrets and variables, Actions: add
   `KAGGLE_USERNAME` (your Kaggle user name) and `KAGGLE_API_TOKEN` (the token).
   Never put the token in code, issues or chat.
4. GitHub, Actions, "Kaggle training", "Run workflow".

## Results
Open the `sl-sinhala-ai-train` notebook on Kaggle: `sample.txt` is generated text and
`metrics.json` has the validation loss (lower is better). Results of a run are copied into the
checkpoint dataset when the next run starts.

## Data and rights
Text comes from Sinhala Wikipedia (CC BY-SA 4.0; keep the attribution if you share the model or data).
This path does not go through the repository's corpus review workflow. The owner accepts that by
merging it. The checkpoint dataset and notebook are private.

## Self experiment
Every night the "Self experiment" workflow trains the current settings and three variations for
600 steps each, on the same data and seed. A clearly better one is proposed as a pull request that
changes `kaggle/champion.json`. Nothing changes until the owner merges it. Short trials favour
settings that learn quickly, which may not be best for long training.

To get pull requests, enable repository Settings, Actions, General,
"Allow GitHub Actions to create and approve pull requests".
