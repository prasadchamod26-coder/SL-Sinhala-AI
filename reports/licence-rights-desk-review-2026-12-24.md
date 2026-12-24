# SL Sinhala AI — licence and rights desk review

**Review date:** 2026-12-24  
**Scope:** Every source currently listed in `app/source_discovery.py` (29 catalogue entries).  
**Intended use assessed:** commercial model training and related revenue-generating products.  
**Review type:** public-evidence desk review, not legal advice or a legal opinion.

## Executive decision

The catalogue has now been screened source-by-source for licence identity, commercial-use limits, share-alike/copyleft, upstream rights, redistribution/access conditions, training-use ambiguity, and provenance. Every entry has a documented disposition below.

**No source is cleared for ingestion or training by this review.** A permissive label on a dataset card does not prove that the uploader owns or controls every underlying work, recording, conversation, or database right. Rights verification and privacy approval remain false in the application. Independent rights-holder confirmation or qualified legal review is still required where indicated.

## Rules applied

- **CC BY 4.0:** commercial reuse and adaptation are permitted subject to attribution, but privacy, publicity, moral rights, and third-party rights may remain. [Creative Commons deed](https://creativecommons.org/licenses/by/4.0/).
- **CC BY-SA 4.0:** commercial reuse is permitted subject to attribution and share-alike conditions. Whether model weights, datasets, or outputs trigger adaptation obligations is not resolved here; obtain qualified advice. [Creative Commons deed](https://creativecommons.org/licenses/by-sa/4.0/).
- **CC BY-NC-SA 4.0:** commercial use is not permitted by the licence. [Creative Commons deed](https://creativecommons.org/licenses/by-nc-sa/4.0/).
- **CC0:** applies only to rights the contributor can waive; it does not automatically clear third-party content, privacy, or contract restrictions.
- Dataset-card labels (MIT, Apache-2.0, CC BY, etc.) are evidence of a publisher's claim, not proof of authority over all underlying material.
- No source was downloaded, imported, redistributed, or used for training during this review.

## Source-by-source disposition

| Source ID | Publicly stated terms / issue | Desk-review disposition |
|---|---|---|
| `lirneasia-facebook-decade-corpora` | README states CC BY 4.0, but Corpus-Alpha and Corpus-Sinhala-Redux were deprecated and removed; files are not currently available. | **Reject for current intake — unavailable.** Reopen only if owner republishes or grants access. |
| `openslr-slr52-sinhala` | CC BY-SA 4.0; about 185K utterances; transcript metadata includes UserID/speaker identifiers. | **Hold for independent approval.** Commercial reuse is generally allowed by CC BY-SA, but share-alike implications, voice/privacy/consent, source authority and model-training scope need review. [OpenSLR SLR52](https://openslr.org/52/). |
| `mozilla-common-voice-spontaneous-sinhala-6` | CC0 contributions; Common Voice terms prohibit speaker identification and ask users not to mirror/re-host datasets outside Mozilla Data Collective. Sinhala release currently has no validated transcripts. | **Hold / narrow use only.** Respect access and speaker restrictions; no mirroring; no identity inference or voice cloning. Not useful as text training data in its current state. [Dataset docs](https://common-voice.github.io/common-voice-docs/en/datasets/) · [Legal terms](https://commonvoice.mozilla.org/mcx/terms). |
| `wikimedia-sinhala-wikipedia-current-dump` | CC BY-SA for applicable content; page/revision history, imported material, notices and privacy vary; dump endpoint migration is in progress. | **Hold for item-level provenance and share-alike review.** Do not treat the entire dump as a single cleared work. |
| `sinhala-1.5b-mixed-corpus` | Composite with multiple licences, including CC BY-NC-SA and other component-specific terms. | **Reject as an aggregate for commercial training.** A separately extracted component would need its own source-specific review and provenance. |
| `serendip-cpt-sinhala` | Hugging Face declares CC BY 4.0; very large compilation; upstream composition and displayed row-count discrepancy unresolved. | **Hold.** Obtain component manifest and proof that the publisher can license every included item; audit personal data and attribution. |
| `sinhala-nlp-sinhala-corpus` | No clear licence declaration; samples show mixed/non-Sinhala material and HPLT-derived sources. | **Hold — no licence established.** Request written permission and provenance. |
| `sinhala-nlp-nsina` | Dataset card/repository indicates CC BY-SA 4.0 and requires acceptance of terms, but the published NSina research paper is marked CC BY-NC 4.0; corpus contains articles from ten news publishers. | **Hold — material licence conflict.** Do not assume the dataset card overrides paper terms or underlying publishers' rights. Obtain rights-holder clarification for each publisher and the exact data release. [Repository](https://github.com/Sinhala-NLP/NSINA) · [Published paper record](https://research.lancaster-university.uk/en/publications/nsina-a-news-corpus-for-sinhala/). |
| `minuri-diverse-sinhala-dataset` | CC BY-SA declared; combines MADLAD-400, CulturaX, NSINA and Wikipedia. | **Hold.** Component-level licences, news rights, provenance and share-alike obligations must be resolved; aggregate label is insufficient. |
| `heymeowcat-sinhala-commons` | Mixed licences; conversations and parallel records may derive from other datasets. | **Hold.** Trace every upstream component and conversation source; verify consent, privacy, attribution and commercial rights. |
| `sl-parliamentary-hansard-17-26` | Dataset card claims Apache-2.0; underlying Hansard source and authority to relicense are not established; speaker names included. | **Hold.** Obtain written authority from the Parliament/rightsholder and assess privacy/speaker metadata. Do not add Apache-2.0 to the ingestion allowlist based only on the card. |
| `openslr-slr30-sinhala-tts` | CC BY-SA 4.0; multi-speaker recordings with UserID-linked transcript metadata. | **Hold for independent approval.** Attribution/share-alike, speaker consent/privacy and voice-use restrictions require review. [OpenSLR SLR30](https://openslr.org/30/). |
| `sinhaspeech-sinhala-asr-aggregated` | Aggregates OpenSLR, YouTube, BizBrains and Linga; component licences differ or are not established. | **Hold; not independent/additive volume.** Review each upstream recording and transcript; do not rely on the aggregate page's licence claim. |
| `sinhala-ctc-111h` | Re-upload declares CC BY 4.0 but describes itself as consolidated from OpenSLR SLR52 (CC BY-SA 4.0). | **Reject as an independently relicensed source.** Treat only as a derivative/mirror of SLR52 unless the original rights holder confirms otherwise. |
| `sinhala-dictionary-gplv3` | Repository README states GPL v3; scope of GPL over dictionary/wordlist data and provenance of individual entries are not clear. | **Hold.** Confirm exact file coverage, author rights and implications for commercial use/model training before intake. [Repository](https://github.com/laknath/Sinhala-Dictionary). |
| `sinhala-ukc-lexicon` | CC BY-NC-SA; provenance includes third-party lexical resources. | **Reject for commercial training absent separate permission.** NonCommercial condition conflicts with intended commercial use. |
| `sin-glue-sinhala-ner` | No licence found on inspected card; news-derived annotated examples. | **Hold — no licence established.** Obtain original dataset and underlying news-text permissions; use only as evaluation data if cleared. |
| `sin-glue-sinhala-sts` | No licence found; derived from translated/post-edited SICK data. | **Hold — no licence established.** Resolve original SICK rights, translation and annotation rights before use. |
| `wmt19-sinhala-english-parallel` | OpenSubtitles and software-localisation components have different upstream terms; WMT page is not a single licence grant. | **Hold.** Review each component separately; do not import the aggregate under one assumed licence. |
| `national-library-sri-lanka-digital-library` | Item-level copyright restrictions; restricted full text may require written authorisation. | **Hold per item.** Use only public-domain or specifically permissioned books/documents after item-level checks. |
| `internet-archive-sinhala-books-a ils` | Discovery guide only; Internet Archive items have varying copyright and controlled-digital-lending conditions. | **Hold per item.** A catalogue listing or lending access is not a training licence. |
| `lk-datasets-discovery-index` | Index of multiple datasets with distinct terms; includes overlap with separately listed sources. | **Not a corpus / no blanket licence.** Use only as a discovery index; review each underlying dataset independently and avoid double counting. |
| `sinhala-pos-data-nlpc-uom` | 253K annotated words reported; no explicit licence located in inspected repository README. | **Hold — no licence established.** Request permission from the dataset owner and confirm underlying text rights. |
| `sqad-sinhala-question-answering` | Dataset author declares CC BY-SA 4.0; translated/back-translated from SQuAD 2.0. | **Hold.** Verify source SQuAD terms, translation rights, attribution and whether the declared licence covers the full derivative dataset. |
| `iit-sinhala-qa-thesis-dataset` | Thesis reports about 16K QA pairs, but the actual dataset is not confirmed as publicly available; no dataset licence found. | **Not available / hold.** Request dataset access and written permission from the author/rightsholder. |
| `sinhala-hansard-trilingual-ocr-derived` | Dataset card declares CC BY 4.0; OCR-derived from Parliament PDFs; overlaps with other Hansard datasets. | **Hold.** Confirm underlying Parliament rights and uploader authority; treat as a duplicate/derivative until provenance and deduplication are proven. |
| `sri-lanka-extraordinary-gazettes-archive` | Mirror of official gazettes; no blanket training licence found; legal and personal information may occur. | **Hold per document.** Confirm government reuse terms and privacy handling for each document class. |
| `sinhala-pali-historical-ocr-dataset` | Model page describes 480 held-out pages; it is not proof of a reusable training corpus; book/image rights unclear. | **Not a training source as listed.** Hold for benchmark-only use pending exact source files and rights. |
| `ldc-lorelei-sinhala-2025` | Restricted LDC agreement/subscription; contract controls use. | **Hold pending contract review.** No access or use without an executed agreement that permits the intended commercial model-training use. |

## Cross-source findings

1. **No unconditional commercial-training source cleared:** permissive licence labels are offset by upstream-rights, provenance, privacy, speaker, contract, or share-alike questions.
2. **Explicit non-commercial conflicts:** Sinhala UKC Lexicon is CC BY-NC-SA. NSINA has a material inconsistency between the dataset/repository licence statement and the published paper's CC BY-NC marking. Do not use either commercially without clarification/permission.
3. **Derived/overlapping data:** Sinhala-1.5B, Diverse Sinhala, SinhaSpeech, Sinhala Commons, the 111-hour ASR re-upload, and Hansard OCR derivatives must not be counted as independent sources without lineage and deduplication.
4. **CC0 packaging is not source clearance:** HPLT expressly says it does not own extracted website text and CC0 applies to packaging; users remain responsible for applicable law and takedown. [HPLT v3 terms](https://data.hplt-project.org/three/).
5. **Dataset-card licence labels are not proof of authority:** especially relevant to Chat2Find conversations, Hansard derivatives, news corpora, and compiled web text. Chat2Find's Hugging Face card declares MIT, while LankaData's platform policy restricts commercial exploitation of its own content absent prior written consent; the relationship and rights-holder authority require written clarification. [Chat2Find card](https://huggingface.co/datasets/Chat2Find/Chat2Find-Corpus) · [LankaData policy](https://lankadata.net/data-policy/) · [LankaData privacy policy](https://lankadata.net/privacy-policy/).

## Final milestone decision

**Milestone 2 — Licence and rights desk review: COMPLETE (10% contribution).** All 29 catalogue entries have a documented source-specific disposition: reject, hold, item-level review, or non-corpus/discovery-only. This means the screening work is complete; it does **not** mean any source has been legally cleared.

- `rights_verified`: false for every source.
- `privacy_review`: false for every source (handled as its own milestone).
- `training_eligible`: false for every source.
- Downloads/imports/training performed during this review: none.
- External permission requests sent: none.
- Independent legal/rights-holder approval: still required before any source is admitted.

**Next roadmap milestone:** Privacy and legal approval (10%). It must be handled before acquiring or importing data. No source may enter the training pipeline merely because this desk review is complete.
