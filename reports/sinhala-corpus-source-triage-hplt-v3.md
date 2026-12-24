# Sinhala corpus source triage — HPLT v3, HPLT v2, and composite corpora

**Research date:** 2026-12-24  
**Decision:** Prioritise a source-specific review of the HPLT v3 Sinhala (sin_Sinh) release. Do not yet download it into the training pipeline or mark it approved.  
**Purpose:** Identify a large Sinhala text source while keeping source rights, packaging rights, privacy, and technical suitability separate.

## 1. Best next candidate: HPLT v3 Sinhala

Official HPLT v3 catalogue currently lists Sinhala (sin_Sinh) with:
- CC0 label for the HPLT dataset release/packaging;
- approximately 1.80 million documents;
- approximately 2.92 billion tokens;
- approximately 5.98 billion characters;
- approximately 39.03 million segments;
- downloadable sorted release around 3.56 GB;
- source description: Common Crawl / Internet Archive (CC/IA).

Official sources:
- HPLT v3 catalogue: https://hplt-project.org/datasets/v3.0
- HPLT v3 download portal and terms: https://data.hplt-project.org/three/
- HPLT v2 Sinhala page: https://hplt-project.org/datasets/v2.0
- HPLT v2 download portal: https://data.hplt-project.org/two/

### Critical licence distinction

HPLT's published terms explicitly state that HPLT does not own the text extracted from source websites, licenses only the actual packaging under CC0, leaves users responsible for applicable legal frameworks, and operates a notice-and-takedown process.

Therefore, the CC0 label must not be interpreted as HPLT granting blanket copyright permission for every underlying web page or every item of extracted text. Before commercial model training, the project must assess source-level rights, web terms, privacy/personal data, and applicable text-and-data-mining rules. CC0 packaging is helpful, but it is not a complete rights clearance for the underlying content.

## 2. HPLT v2 as independently corroborated source

The Sinhala-1.5B-corpus card attributes 934,236,876 tokens and 1,152,703 documents to HPLT 2.0 and lists the component licence as CC0. HPLT's own v2 page confirms a Sinhala release and describes the packaging-only CC0 terms. Prefer obtaining HPLT data directly from HPLT, rather than extracting the HPLT subset from a mixed-licence downstream corpus.

## 3. Do not ingest the Sinhala-1.5B composite as a single licensed dataset

The public Sinhala-1.5B-corpus card reports approximately 2.33 million rows and 23.9 GB, and combines six source corpora with different licences:
- HPLT 2.0 — CC0 packaging
- FineWeb2 — ODC-By 1.0
- NSina — CC BY-NC-SA 4.0
- FacebookDecadeCorpora — CC BY 4.0
- SinMin — CC BY
- SemiSOLD — CC BY 4.0

Its own card says each component's original licence is retained and users must comply with each component's terms, including non-commercial and share-alike conditions. The source field enables filtering, but the full composite is not a single blanket commercial-training licence. Do not import the whole composite. A separately extracted HPLT-only subset would still require provenance and underlying-source review.

Dataset: https://huggingface.co/datasets/sinhala-nlp/sinhala-1.5B-corpus

## 4. LIRNEasia FacebookDecadeCorpora — rights promising, files unavailable

The original project README states CC BY 4.0, which permits commercial reuse with attribution. However, the same current README explicitly says both Corpus-Alpha and Corpus-Sinhala-Redux have been deprecated and removed from public access; the repository currently lists only README.md and stopwords.txt. Do not try to reconstruct or scrape removed content. This is not presently an obtainable corpus candidate unless LIRNEasia independently republishes or grants access.

Repository: https://github.com/LIRNEasia/FacebookDecadeCorpora
Original publication: https://lirneasia.net/2020/07/sinhala-language-corpora-and-stopwords-from-a-decade-of-sri-lankan-facebook/

## 5. Public-sector data.gov.lk — possible supplemental source, not yet a corpus

Sri Lanka's Open Data portal terms permit commercial and non-commercial reuse of information published through the portal, subject to applicable copyright law, third-party rights, privacy requirements, source acknowledgement, and accurate representation. This may be useful for a small, high-quality government-domain Sinhala supplement if individual datasets actually contain Sinhala text and their source agency metadata confirms rights and privacy status.

Portal terms: https://data.gov.lk/about-data-sharing

No specific Sinhala text dataset has yet been identified on the portal. Do not count it as acquired data.

## 6. Recommended next sequence

1. Create an HPLT v3 Sinhala source-specific licence worksheet using the existing licence-review tool.
2. Record exact release/version, mapping file, download URL, checksums, metadata schema, source domains, and source/register labels before any download.
3. Request or inspect the HPLT source-provenance and takedown details; distinguish packaging CC0 from underlying content rights.
4. Ask an authorised independent reviewer to assess commercial model training, privacy, personal data, and applicable TDM rules.
5. Only after written approval, download a bounded HPLT Sinhala sample to a quarantine/review area, not the training corpus.
6. Run source-domain, PII/privacy, quality, language, and duplicate audits. Keep provenance per document.
7. Import only records with source-specific approval and complete evidence.

No external request has been sent. No HPLT files have been downloaded or imported. No training has been run.

## 7. Project status and fixed roadmap accounting

This work improves source discovery and selects a concrete high-volume candidate. It does not complete the licence-review milestone, privacy approval, or data acquisition milestone.

- Milestone 1 — Find data sources: complete (5%).
- Milestone 2 — Licence and rights review: not complete (10%).
- Milestones 3–12: not complete (85%).
- Verified overall progress remains 5%; this research adds 0% under the fixed sequential roadmap.
