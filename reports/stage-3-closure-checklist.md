# SL Sinhala AI — Stage 3 closure checklist

**Milestone:** Privacy and Legal Approval  
**Fixed roadmap contribution:** 10%  
**Current decision:** OPEN / NOT APPROVED  
**Rule:** This checklist is an evidence tracker, not an approval. A checked box requires a verifiable evidence reference. Do not mark a source approved merely because a form is complete.

## 1. Project-level accountability

- [ ] Name the human/legal person acting as project controller, with country and contact channel.
- [ ] Document controller/processor roles for every collaborator and service provider.
- [ ] Map data flow from source to acquisition, quarantine, review, storage, training, backups, checkpoints and deletion.
- [ ] Confirm hosting, backup, support-access and collaborator locations.
- [ ] Document access roles, least-privilege controls, encryption, audit logging and secret handling.
- [ ] Establish retention schedule, deletion process, backup expiry and downstream deletion propagation.
- [ ] Establish data-subject request and incident/breach response procedures; test both.
- [ ] Obtain a qualified Sri Lankan privacy lawyer's written review of the law in force on the actual processing date, including commencement orders, territorial scope, lawful basis, notices, transfers, processor contracts and whether a DPIA or other formal step is required.

Evidence references:
- Controller/role record: [ ]
- Data-flow map: [ ]
- Hosting/processor inventory: [ ]
- Security-control test: [ ]
- Retention/deletion test: [ ]
- Request/incident-response test: [ ]
- Independent legal opinion: [ ]

## 2. Source-by-source review (all 29 catalogue entries)

Use `reports/privacy-source-approval-register.csv` as the source register. For each source proposed for use:

- [ ] Exact source owner and authorised contact verified.
- [ ] Exact dataset release/version/files and collection date recorded.
- [ ] Source manifest and SHA-256 checksums recorded.
- [ ] Data-subject groups and personal/sensitive data categories identified.
- [ ] Collection method, source notice and consent/lawful-basis evidence obtained.
- [ ] AI training and commercial-use purpose specifically covered by evidence.
- [ ] Copyright/database/recording/contract permission separately verified.
- [ ] Children/vulnerable-person and sensitive-data exposure assessed.
- [ ] Data minimisation and redaction plan documented and tested on a controlled sample.
- [ ] Retention, deletion and data-subject request route confirmed.
- [ ] Hosting/cross-border/processor terms reviewed.
- [ ] Memorisation, extraction, identity inference and voice risks assessed where relevant.
- [ ] Independent reviewer is named, qualified for the review, and not the uploader/developer seeking approval.
- [ ] Reviewer decision, date, conditions and signed evidence stored.
- [ ] Human project owner accepts the source-specific decision and restrictions.

A source stays **HOLD** if any item is missing, ambiguous, contradictory or unverifiable. Exclude rather than guess.

## 3. Mandatory source exclusions until separately approved

- [ ] No raw speech or speaker-linked metadata.
- [ ] No social-media posts, profiles, private messages or conversation logs without explicit authority and appropriate notice/consent.
- [ ] No children or vulnerable-person data.
- [ ] No health, financial, biometric, sexual-life, political, religious, criminal-offence or other sensitive personal data.
- [ ] No credentials, secrets, national IDs, personal contact details or precise home/work addresses.
- [ ] No private, leaked, confidential, behind-login or access-controlled material.
- [ ] No source with unclear provenance, missing rights or no removal process.

## 4. Independent review and final decision

- [ ] Independent privacy/legal reviewer has reviewed project-level controls and every source proposed for the first release.
- [ ] Reviewer has recorded unresolved risks, exclusions, mitigations and residual-risk decision.
- [ ] Qualified counsel has confirmed applicable Sri Lankan legal requirements as of the actual processing date.
- [ ] Human project owner has accepted the written advice and authorised only the exact approved scope.
- [ ] Approval evidence is stored in the repository without exposing personal or confidential documents publicly; sensitive evidence belongs in an appropriately restricted location.

## 5. Gate and roadmap accounting

Until all project-level requirements and the source-specific requirements for the intended first batch are evidenced and independently approved:

- `privacy_review=false`
- `training_eligible=false`
- Every source remains `HOLD`.
- Do not download, import, annotate or train on candidate personal data.
- Do not begin Stage 4 (approved data acquisition).

**Stage 3 may be marked complete only after actual independent sign-off and the required evidence exists.** Repository documentation, automated tests, blank templates and self-attestation do not constitute legal/privacy approval.

## 6. Current status

- Preliminary risk mapping: documented.
- Source register: 29 entries, all HOLD.
- Source-owner requests sent: none confirmed.
- Consent/lawful-basis evidence: not supplied.
- Independent legal/privacy sign-off: not supplied.
- Raw source inspection: not performed.
- Stage 3 contribution earned: 0%.

**Fixed roadmap:** Stage 1 = 5%, Stage 2 = 10%, cumulative = **15%**. Stage 3 is the next +10% milestone; cumulative would become 25% only after verified closure. Remaining now: **85%**.
