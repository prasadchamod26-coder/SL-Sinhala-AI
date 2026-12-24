# OpenSLR SLR52 — Licence Research Draft (Not Legal Approval)

**Status:** Research draft only. Not a completed human licence review.  
**Source ID:** `openslr-slr52-sinhala`  
**Research date:** 2026-12-24  
**Intended use under review:** Commercial model training and related products.

## 1. Source facts verified from the publisher page

- OpenSLR identifies the resource as SLR52, a Sinhala ASR dataset with approximately 185,000 utterances.
- The publisher page lists the licence as Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0).
- The resource consists of audio files and a TSV containing a file ID, anonymized user ID, and transcription.
- The publisher attributes copyright to Google, Inc. (2016–2018) and notes that the data was manually quality checked but may still contain errors.
- The page provides the licence text, transcript TSV, and audio archives. The audio archives are large; no archive or transcript has been downloaded by this review.

Primary evidence:
- Dataset page: https://openslr.org/52/
- Published licence text: https://openslr.org/resources/52/LICENSE
- Dataset description: https://openslr.org/resources/52/about.html

## 2. Licence terms observed (plain-language summary)

The published CC BY-SA 4.0 text grants worldwide, royalty-free, non-exclusive permission to reproduce and share licensed material and to produce and share adapted material, subject to its conditions.

Observed obligations and limits:
- **Attribution:** When sharing licensed material, retain required creator/copyright/licence/disclaimer notices where supplied, provide the licence reference, and indicate modifications.
- **ShareAlike:** If adapted material is shared, the adapter's licence must be CC BY-SA (same or later version) or a compatible licence. This condition is specifically tied to sharing adapted material; it should not be casually interpreted as automatically applying to every internal model-training process.
- **Database rights:** Where applicable, the licence expressly addresses extraction, reuse, reproduction and sharing of all or a substantial portion of database contents, with related ShareAlike consequences when a substantial portion is included in another protected database.
- **Other rights:** The licence does not itself grant privacy, publicity/personality, patent or trademark rights. The licence also limits the grant to rights the licensor has authority to license.
- **No warranty:** The material is offered as-is/as-available, with no warranty of accuracy or non-infringement.

Relevant licence sections: 2(a), 2(b), 3(a), 3(b), 4 and 5.

## 3. Commercial use and model-training question

The publisher labels the resource CC BY-SA 4.0; that licence is not labelled NonCommercial. However, the licence page does not explicitly state an AI/ML training permission or explain how model training, model weights, generated outputs, memorization, or commercial deployment should be treated.

**Finding:** Commercial use is not expressly prohibited by a NonCommercial condition in the published licence, but the precise application of copyright/database rights, ShareAlike and attribution to the proposed commercial model-training and product workflow remains unresolved. This draft does not make a legal determination.

## 4. Unresolved rights, privacy and provenance questions

1. Confirm that the licence applies to every transcript row and every audio file intended for use, not merely the dataset collection as a whole.
2. Identify the relevant licensors and confirm that they had authority to license all included recordings and transcripts.
3. Obtain and inspect the original collection/participant consent and release terms, including whether commercial ML training and downstream commercial products were within the stated scope.
4. Determine whether anonymized user IDs can be linked to people using other available information, and assess privacy/re-identification risk.
5. Confirm whether the dataset contains third-party quotations, copyrighted readings, imported material, or other content not covered by the stated licence.
6. Obtain a jurisdiction-specific legal assessment of text/data mining, copyright, database rights, model training, model outputs and ShareAlike implications.
7. Define attribution and provenance retention for the training corpus, model documentation and any redistribution.
8. Confirm whether any separate OpenSLR, Google, collection-platform or contributor terms apply in addition to the CC licence.

## 5. Recommendation

**Decision: HOLD FOR CLARIFICATION.**

Do not download into the production corpus, import, train on, or mark this source training-eligible until the unresolved scope, consent, privacy, provenance and model-training questions are answered by an authorized independent rights/legal reviewer.

A later reviewer may change this recommendation only with documented evidence. This draft is not a substitute for that review.

## 6. Approval state

- Human reviewer: Not assigned
- Human review date: Not completed
- Rights verified: **No**
- Privacy review: **No**
- Training eligible: **No**
- Independent legal/rights approval: **Required**
- Dataset downloaded: **No**
- Used for training: **No**
