# Chat2Find Corpus — source and rights research draft

**Research date:** 2026-12-24  
**Status:** HOLD — do not download, ingest, redistribute, or train pending written clarification and independent review.  
**Scope:** Publicly listed `Chat2Find/Chat2Find-Corpus` dataset only. The separate instruction/reasoning dataset is not covered by this note.

## 1. Why this source matters

The Hugging Face dataset page identifies Sinhala, Tamil, and English text in JSON format, displays a MIT licence, and reports approximately 279k rows. Its preview contains conversational records with Sinhala and code-mixed content. LankaData's release announcement describes the corpus as approximately 255 million tokens and 279,248 records, intended for continual pre-training and supervised fine-tuning.

This is a potentially valuable trilingual conversational resource, but the dataset's size and stated purpose do not establish that every underlying conversation was collected with permission for third-party commercial model training.

## 2. Evidence reviewed

- Hugging Face dataset card: https://huggingface.co/datasets/Chat2Find/Chat2Find-Corpus
  - Public page displays `License: mit`, languages Sinhala/Tamil/English, JSON, and approximately 279k rows.
  - Preview metadata identifies `chat2find.com` as the source.
  - Dataset card describes the data as derived from real-world interactions on the Chat2Find platform.
- LankaData announcement: https://lankadata.net/lankadata-hosts-chat2find-trilingual-ai-corpus-paving-the-way-for-sri-lankas-first-fine-tuned-llm/
  - Dated 2026-04-08; describes ~255M tokens / ~279,248 records and says the corpus is released under MIT for CPT/SFT.
- LankaData Data Policy: https://lankadata.net/data-policy/
  - The currently published policy says use is permitted for personal, academic, research, and non-commercial purposes.
  - It prohibits commercial reproduction, distribution, sale, sublicensing, exploitation, modification, or derivative works without prior written consent.
- LankaData Privacy Policy: https://lankadata.net/privacy-policy/
  - Says datasets are sourced from publicly available records and that personal data may appear within public records subject to the original source context.
  - This policy does not itself establish the consent or lawful basis for the specific Chat2Find conversations in the corpus.

## 3. Important distinction: MIT label vs platform terms

The Hugging Face dataset card displays MIT. However, the separately published LankaData policy contains a non-commercial limitation and requires prior written consent for commercial exploitation of LankaData content. The relationship and precedence between:
1. the MIT licence attached to the exact Hugging Face dataset files;
2. Chat2Find's ownership and authority to license all included conversation content; and
3. LankaData's website/platform terms

are not resolved by the public materials reviewed here.

Do not assume the MIT label alone resolves third-party rights, privacy, consent, or platform-contract questions. Do not assume LankaData's general terms automatically govern files distributed independently on Hugging Face either. Obtain a written, dataset-specific statement from the rights holder and have it independently reviewed.

## 4. Required written clarifications

Before any download or ingestion for this project, request written confirmation covering:

1. **Rights-holder authority:** Who owns or controls the corpus and has authority to license every included conversation and any embedded third-party material?
2. **Commercial model training:** Does the exact public corpus licence expressly permit commercial use for pre-training, continued pre-training, fine-tuning, evaluation, and development of a revenue-generating AI?
3. **Licence scope:** Does the MIT licence apply to the complete downloadable dataset files and all records, or only the compilation/packaging or code?
4. **User notice and consent:** Were platform users clearly informed that their conversations could be published and used by third parties to train commercial AI systems? What opt-out/deletion process applies?
5. **Personal and sensitive data:** What screening, redaction, and removal process was applied to names, contact details, health, financial, location, or other sensitive content?
6. **Third-party content:** How were copyrighted excerpts, quoted material, and content supplied by external tools or sources handled?
7. **Data subject requests:** How will corrections, deletion requests, and licence/consent withdrawals be communicated to downstream users?
8. **Attribution and restrictions:** Are there any additional attribution, access, redistribution, retention, or use restrictions beyond the displayed MIT licence?
9. **Version and provenance:** Provide the exact dataset version, immutable revision/commit, file list, checksums, collection period, and a provenance/rights statement.

## 5. Separate paid instruction/reasoning dataset — not approved by this review

A separate public sample page, https://huggingface.co/datasets/Chat2Find/Chat2Find-Instruct-Reasoning-Sample, identifies itself as a 5,000-record preview. It says the full 279,260-record, 1.8 GB dataset is gated and requires purchase of a commercial/advanced-research licence. The sample's MIT label must not be treated as a licence for the gated full dataset. No purchase, access request, or download is authorised by this research note.

## 6. Project decision

- Source discovery: **candidate found**.
- Licence review: **incomplete; hold for clarification**.
- Privacy review: **not approved**.
- Rights verified: **false / not established**.
- Training eligible: **false**.
- Downloaded or imported into SL-Sinhala-AI: **no**.
- Training performed: **no**.
- Independent legal/rights approval: **required**.

The next legitimate action is to request a written, dataset-specific rights and privacy statement from Chat2Find/LankaData. No external message has been sent by this project.

## 7. Roadmap accounting

This research adds evidence to source discovery and identifies a high-value candidate. It does not complete the licence-review milestone, privacy approval, or data acquisition milestone. Under the fixed sequential roadmap, no additional overall percentage is counted at this stage.
