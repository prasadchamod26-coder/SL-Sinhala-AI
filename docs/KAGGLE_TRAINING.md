# Kaggle training

A small Sinhala GPT (about 29 million parameters) is trained from scratch on a free Kaggle GPU.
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
Text comes from Sinhala Wikipedia, Wikibooks and Wiktionary (CC BY-SA 4.0; keep the attribution if you share the model or data).
`metrics.json` has `extra_characters`: how much text each extra source gave (`null` = the download failed).
This path does not go through the repository's corpus review workflow. The owner accepts that by
merging it. The checkpoint dataset and notebook are private.

## Self experiment
Every night the "Self experiment" workflow trains the current settings and three variations for
600 steps each, on the same data and seed. A clearly better one is proposed as a pull request that
changes `kaggle/champion.json`. Nothing changes until the owner merges it. Short trials favour
settings that learn quickly, which may not be best for long training.

To get pull requests, enable repository Settings, Actions, General,
"Allow GitHub Actions to create and approve pull requests".

## ප්‍රශ්න-උත්තර data

Wikipedia ලිපිවල "X යනු ..." කියන පළමු වාක්‍යයෙන් ප්‍රශ්න-උත්තර යුගල හැදෙනවා (`app/qa_data.py`), training data වලින් උපරිම 5%ක් විදිහට.
හැම run එකකම `metrics.json` එකේ `answers` යටතේ උත්තර 20ක් එනවා: `learned` = ඉගෙනගත් ලිපිවලින්, `unseen` = දැකලා නැති ලිපිවලින්.
`article` කියන්නේ Wikipedia වාක්‍යය (CC BY-SA 4.0); `answer` එක model එක ලියපු එක. හරිද කියලා බලන්නේ හිමිකරු.

## තර්ක විභාගය

`app/reasoning.py` එකෙන් එකතු කිරීම, අඩු කිරීම සහ සංසන්දන ප්‍රශ්න පියවර සමඟ හැදෙනවා (training data වලින් උපරිම 5%ක් විතර).
විභාගයේ ඉලක්කම් යුගල සහ නම් පුහුණුවේ නැහැ. ලකුණු `metrics.json` එකේ `reasoning` යටතේ එනවා; සිංහල විභාග ලකුණුවලට එකතු වෙන්නේ නැහැ.

## App එකේ model එක

හැම run එකකම කලින් run එකේ checkpoint එක `tools/export_model.py` මගින් `sinhala-model.slm` (60 MB පමණ) බවට හැරිලා `model` කියන GitHub prerelease එකට යනවා.
App එකේ **My Model** පිටුවෙන් download කරලා phone එකේම දුවවන්න පුළුවන් (`SinhalaModel.kt`). Weights public වෙනවා, CC BY-SA 4.0 යටතේ.

## ලොකු model එක (v2)

Layers 8, width 512. Notebook එකේ නම `sl-sinhala-ai-train-v2`. පළමු model එකේ notebook සහ checkpoint එක එහෙමම තියෙනවා.
App එකට යන model එක මාරු වෙන්නේ `tools/release_gate.py` pass වුණොත් විතරයි (validation loss 1.69 හෝ අඩු, විභාගය 80%+, තර්කය 70%+).
