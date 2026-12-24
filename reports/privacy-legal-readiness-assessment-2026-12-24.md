# SL Sinhala AI — Privacy and Legal Readiness Assessment

**Assessment date:** 2026-12-24  
**Project:** SL-Sinhala-AI  
**Intended processing:** acquisition, storage, cleaning, annotation and commercial model training using Sinhala and Sinhala-containing data.  
**Assessment type:** desk-based privacy risk assessment and implementation readiness review. This is not legal advice, a statutory Data Protection Impact Assessment (DPIA), a regulator approval, or consent from any data subject/data owner.

## 1. Decision summary

**Status: NOT APPROVED — DATA COLLECTION, IMPORT AND TRAINING MUST REMAIN BLOCKED.**

The repository metadata and available source descriptions were reviewed for privacy and legal risk. The project has not downloaded the candidate corpora for inspection, has not identified a legally accountable data controller/processor arrangement, has not obtained data-subject consent or rights-holder permissions, and has not appointed an independent privacy/legal reviewer. Therefore it would be inaccurate to declare the Privacy & Legal Approval milestone complete.

This report completes the project's preliminary privacy risk mapping and defines the required controls. It does not complete the external approvals required to close the milestone.

## 2. Sri Lankan legal position checked on 2026-12-24

The Data Protection Authority of Sri Lanka states that the Personal Data Protection Act, No. 9 of 2022 was amended by Act No. 22 of 2025. The DPA's current implementation notice says sections 2 and 3 and Parts I and III are scheduled to commence on **1 January 2027** under Gazette Extraordinary No. 2498/16 of 22 July 2026. The DPA page states that Part V and Parts VI, VIII, IX and X are already in operation, while the commencement of other parts is subject to Gazette orders. This assessment is dated 24 December 2026, shortly before the scheduled date; the legal position must be rechecked immediately before any personal-data processing begins.

Official references:
- DPA implementation status: https://www.dpa.gov.lk/background
- DPA FAQs: https://dpa.gov.lk/faqs
- Personal Data Protection Act and Amendment Act: https://www.dpa.gov.lk/dataprotectionact
- Gazette Extraordinary No. 2498/16 (22 July 2026): https://www.documents.gov.lk/
- Personal Data Protection (Amendment) Act, No. 22 of 2025: https://documents.gov.lk/view/acts/2025/10/22-2025_E.pdf

**Required legal check:** A Sri Lankan-qualified privacy lawyer must confirm the exact provisions and Gazette orders in force on the actual processing date, the project's territorial scope, controller/processor roles, lawful basis, notices, retention, data-subject handling, cross-border processing, security duties, breach handling and any required DPIA/registration/contractual steps. This report does not make those determinations.

## 3. Project-wide data protection principles and mandatory controls

| Area | Minimum control before any source is admitted |
|---|---|
| Accountability | Identify the human/legal person acting as controller; document any processors, their locations, responsibilities and written instructions. |
| Purpose and necessity | Write a narrow purpose for each dataset and prove each field is necessary. Do not collect data simply because it is available. |
| Lawful basis and transparency | Record a valid legal basis and the applicable notice/consent evidence for the specific source and intended model-training use. Public availability is not consent. |
| Data minimisation | Exclude direct identifiers and unnecessary quasi-identifiers before storage; do not collect raw personal data where de-identified or synthetic material is sufficient. |
| Sensitive/high-risk information | Exclude or separately gate health, biometric, financial, child, political, religious, sexual-life, criminal-offence and other sensitive/special-category material pending explicit legal review. |
| De-identification | Remove names, phone numbers, email addresses, national IDs, addresses, account IDs, faces, voice identifiers, precise locations and unique personal narratives where not strictly necessary. Treat pseudonymised data as personal data if re-identification remains possible. |
| Audio and voice | Require documented speaker consent and permitted purposes; prohibit speaker identification, voice cloning, identity inference and biometric profiling. Remove speaker IDs and metadata unless specifically justified and approved. |
| Free text | Screen for personal data, doxxing, third-party disclosures, minors, health/financial information, credentials, private messages and confidential material. Use human review for uncertain cases. |
| Security | Encrypt data in transit and at rest; restrict access by least privilege; separate raw/quarantine/reviewed/training areas; log access and exports; protect secrets; use secure backups. |
| Retention and deletion | Set source-specific retention periods, deletion triggers and backup expiry; maintain a deletion log and a process for downstream derived copies/checkpoints. |
| Data subject requests | Establish a monitored contact channel and a documented process for access, correction, objection, deletion or other applicable requests, subject to the law in force. |
| Breach response | Establish incident detection, containment, evidence preservation, risk assessment, notification decision and a tested response contact tree. |
| Cross-border processing | Record hosting, backups, contractors and access locations; obtain legal review of transfers and processor arrangements before use. |
| Model-specific leakage | Test memorisation and extraction risk; do not train on secrets or sensitive personal data; consider deduplication, filtering, privacy-preserving training and output safeguards. |
| Human approval | Require named independent reviewer sign-off for every source. A developer or dataset uploader cannot self-approve the source's privacy status. |

## 4. Source-by-source privacy risk register

All 29 current catalogue entries are **HOLD** pending the checks below. Risk labels are preliminary based on the public descriptions/catalogue metadata, not on inspection of raw corpus contents.

| Source ID | Preliminary privacy risk | Required privacy checks / disposition |
|---|---|---|
| `lirneasia-facebook-decade-corpora` | High — social media | Files are no longer publicly available. If access is restored, verify original platform collection terms, user notice/consent, account/public-post context, minors, profile identifiers, deletion requests and re-identification risk. Do not scrape or reconstruct removed files. |
| `openslr-slr52-sinhala` | High — speech and speaker metadata | Review speaker consent, recording notices, UserID linkage, voice identifiability, third-party voices, transcripts containing names/locations and restrictions on speaker identification. Remove speaker IDs unless necessary and approved. |
| `mozilla-common-voice-spontaneous-sinhala-6` | High — voice recordings | Respect dataset-specific terms; no speaker identification or voice cloning. Check contributor consent scope, speaker metadata, transcript personal information and dataset access/re-hosting restrictions. Current Sinhala release has very limited validated transcript content. |
| `wikimedia-sinhala-wikipedia-current-dump` | Medium–High — public biographical text | Check biographies of living persons, sensitive personal details, vandalism, deleted/reverted material, page/revision history, imported content and takedown handling. Public visibility does not remove privacy obligations. |
| `sinhala-1.5b-mixed-corpus` | High — mixed web-derived content | No bulk intake. Require component-level provenance and filtering for personal data, sensitive information, minors, credentials, private content and removal requests. |
| `serendip-cpt-sinhala` | High — large mixed compilation | Obtain component manifest and source-level privacy information; inspect for personal data, web identifiers, private content, sensitive categories and deduplication against source corpora. |
| `sinhala-nlp-sinhala-corpus` | High — mixed and unclear provenance | No intake until the owner supplies source-level provenance, collection method, privacy notice/consent evidence and a personal-data filtering description. |
| `sinhala-nlp-nsina` | High — news articles | Assess living-person data, allegations, health/crime/political content, children, contact details, publisher provenance, retention and removal workflow. News publication is not a blanket model-training privacy permission. |
| `minuri-diverse-sinhala-dataset` | High — multi-source derivative | Trace every upstream source; apply the strictest source restrictions; identify overlap with news, web and Wikipedia; document personal-data filtering and removal propagation. |
| `heymeowcat-sinhala-commons` | Very high — conversation data | Require evidence of informed consent from all conversation participants for commercial AI training; remove usernames, handles, private messages, contact details and sensitive disclosures. Exclude any record with uncertain consent or minors. |
| `sl-parliamentary-hansard-17-26` | Medium–High — named public proceedings | Assess personal data, sensitive allegations, witness/victim details, minors, speaker identity metadata and whether full verbatim training is necessary. Public proceedings still require legal and purpose review. |
| `openslr-slr30-sinhala-tts` | High — multi-speaker voice | Confirm speaker consent and permitted training/synthesis uses; prohibit voice identity cloning or impersonation; remove speaker IDs and screen transcripts for personal data. |
| `sinhaspeech-sinhala-asr-aggregated` | Very high — mixed speech sources | Trace each upstream recording (OpenSLR, YouTube, BizBrains, Linga); require per-speaker consent and source permissions; do not assume an aggregator has obtained them. |
| `sinhala-ctc-111h` | High — re-uploaded speech | Treat as a derivative of OpenSLR SLR52 until proven otherwise; apply original speaker-consent and voice restrictions; do not treat the re-upload licence as privacy clearance. |
| `sinhala-dictionary-gplv3` | Low–Medium — lexicon | Check whether entries contain personal names, phone/address examples or user-submitted content; verify contributor provenance. Prefer a filtered word list with unnecessary personal names removed. |
| `sinhala-ukc-lexicon` | Low–Medium — lexical network | Verify provenance and inspect example/definition fields for personal names or sensitive examples; licence separately blocks commercial use absent permission. |
| `sin-glue-sinhala-ner` | High — news-derived annotations | Check named entities and original news text, living-person allegations and annotation metadata; restrict to evaluation only if source privacy and rights are approved. |
| `sin-glue-sinhala-sts` | Medium — translated sentence pairs | Inspect source and translated sentences for identifiers and personal narratives; verify source dataset and annotation provenance; keep separate from training pending approval. |
| `wmt19-sinhala-english-parallel` | Medium–High — subtitles and software text | OpenSubtitles may include personal names, dialogue, minors and private-looking content; software strings may expose usernames, file paths or issue reports. Review each component separately. |
| `national-library-sri-lanka-digital-library` | Medium–High — books and documents | Item-level screening for living-person biographies, unpublished/private records, donor restrictions, children, medical/legal case details and restricted-access materials. Obtain item-level permissions. |
| `internet-archive-sinhala-books-a ils` | Medium–High — digitised books | Verify each item's rights and access mode; exclude controlled-digital-lending-only items and private/unpublished material; screen biographies and sensitive narratives. |
| `lk-datasets-discovery-index` | Unknown — discovery index | It is not a dataset. Inspect each linked dataset independently; never ingest the index's aggregate or assume its listed sources share one privacy policy. |
| `sinhala-pos-data-nlpc-uom` | Medium–High — annotated text | Identify original text source and annotator metadata; remove names/identifiers from examples; obtain institution/owner privacy and reuse approval. |
| `sqad-sinhala-question-answering` | Medium–High — question/answer text | Review translated source passages and answers for personal/sensitive data, minors and unique personal narratives; check upstream SQuAD privacy/provenance and filtering. |
| `iit-sinhala-qa-thesis-dataset` | Unknown — dataset access unconfirmed | Do not seek or import an unverified file. If released, obtain author/institution approval and inspect question/answer pairs for personal and sensitive data. |
| `sinhala-hansard-trilingual-ocr-derived` | Medium–High — OCR of public proceedings | Apply Hansard checks plus OCR error review; ensure OCR has not accidentally exposed redacted or marginal personal information; deduplicate against other Hansard sources. |
| `sri-lanka-extraordinary-gazettes-archive` | Medium–High — official legal notices | Screen for names, addresses, appointments, licence holders, land/property and enforcement details; confirm lawful reuse and whether any notices require redaction or restricted handling. |
| `sinhala-pali-historical-ocr-dataset` | Medium — historical books and OCR images | Verify underlying book/page rights and inspect scans/OCR for modern marginalia, library borrower marks, handwritten notes or personal details. Model card alone is not a training-data grant. |
| `ldc-lorelei-sinhala-2025` | High — incident-language data | Restricted agreement must be reviewed for personal/sensitive incident data, victim/witness identifiers, access controls, permitted training, retention, derivative use and deletion. No access/use before contract approval. |

A fillable source-by-source approval register is maintained at `reports/privacy-source-approval-register.csv`. It starts with every catalogue source on HOLD and leaves independent-review evidence fields blank; it does not grant approval.

## 5. High-risk exclusions for the first training release

Until a qualified reviewer approves a source-specific protocol, exclude:
- Raw voice/audio and any speaker-linked metadata.
- Social-media profiles, posts, private messages and conversation logs.
- Health, financial, biometric, sexual-life, religious, political, criminal-offence and other sensitive personal data.
- Data about children or vulnerable people.
- Passwords, API keys, access tokens, private contact details, national identity numbers and precise home/work addresses.
- Private, confidential, leaked, scraped behind-login, or access-controlled material.
- Any source with unclear provenance, missing privacy notice/consent evidence, or no reliable removal mechanism.

## 6. Project readiness gaps — external actions required

These items cannot be truthfully completed from repository code or public metadata alone:

1. **Controller identity:** human/legal person responsible for the project has not been formally recorded in this assessment.
2. **Processing map:** actual hosting region, backup region, collaborators, processors and access roles have not been confirmed.
3. **Purpose and lawful basis:** no source-specific lawful-basis determination or data-subject notice has been approved by counsel.
4. **Consent/authority evidence:** no speaker, contributor, conversation participant, publisher or institutional permissions have been supplied.
5. **DPIA/legal review:** no independent Sri Lankan privacy lawyer/DPO has signed off the risk assessment or determined whether a statutory DPIA or other formal step is required.
6. **Operational controls evidence:** no production access-control, encryption, deletion, retention, incident-response or data-subject request test evidence has been supplied.
7. **Cross-border review:** processing and transfer locations have not been confirmed.
8. **Source-level inspection:** no raw candidate corpus has been downloaded or scanned; therefore no claim is made that any source is free of personal or sensitive data.

## 7. Required evidence pack to close Stage 3

For each source proposed for the first training batch, obtain and store:
- Named source owner/contact and source-specific controller/processor roles.
- Exact dataset version, files, collection date, source URL and SHA-256.
- Privacy notice/consent or other lawful-basis evidence covering the proposed AI training purpose.
- Data categories and data-subject groups, including whether minors or vulnerable persons may appear.
- A source-specific personal-data inventory and redaction/filtering results.
- Documented retention/deletion and data-subject request procedure.
- Hosting/transfer locations and processor agreements, where applicable.
- Risk assessment/DPIA decision and independent reviewer name, role, date and signed decision.
- Any restrictions on model training, memorisation, voice synthesis, redistribution and downstream products.

## 8. Fail-closed gate for the existing pipeline

The current repository already requires `privacy_review is True`, `rights_verified is True`, non-empty `privacy_notes`, and non-empty `rights_evidence` for every corpus record. The research-to-corpus bridge also requires explicit content review and `approved_for_corpus`. Keep these checks. Do not weaken them to make a milestone appear complete.

Before changing any source record to privacy-approved, require a completed source-specific review, a named independent reviewer, a timezone-aware review date, evidence references, and explicit human approval. If any item is missing or uncertain, retain HOLD.

## 9. Final milestone decision

**Stage 3 — Privacy & Legal Approval: NOT COMPLETE.**

- Preliminary privacy risk register: completed for 29 catalogue entries.
- Project-wide controls and exclusion rules: documented.
- Current Sri Lankan PDPA commencement status: checked against the DPA's published update as at the assessment date.
- Raw-corpus privacy inspection: not performed.
- Controller/processor mapping: not approved.
- Consent/lawful-basis evidence: not supplied.
- Independent legal/privacy sign-off: not supplied.
- `privacy_review`: remains false for every source.
- `training_eligible`: remains false for every source.
- Downloads/imports/training authorised by this assessment: none.

**Roadmap accounting:** No +10% is added. Stage 3 remains pending because its required external approvals and source-level evidence do not exist yet. The fixed overall project progress therefore remains **15%**, with **85% remaining**. Stage 4 (approved data acquisition) must not begin until Stage 3 is genuinely closed.

---
*This report is a project engineering/privacy-readiness artifact, not legal advice. Obtain qualified Sri Lankan legal review and any required data-subject/data-owner permissions before processing personal data.*
