"""Curated, evidence-linked Sinhala data-source discovery (metadata only).

This module does not crawl, download, approve rights, or mark any source training-ready.
Every result remains a candidate for human licence, privacy, quality and provenance review.
"""
from app.safe_output import write_json_new

SOURCE_CATALOG = [
    {
        "source_id": "lirneasia-facebook-decade-corpora",
        "availability_status": "corpus_files_removed_from_public_access",
        "evidence_checked_at": "2026-12-24",
        "title": "Sinhala Language Corpora and Stopwords from a Decade of Sri Lankan Facebook",
        "url": "https://github.com/LIRNEasia/FacebookDecadeCorpora",
        "evidence_url": "https://lirneasia.net/2020/07/sinhala-language-corpora-and-stopwords-from-a-decade-of-sri-lankan-facebook/",
        "language": "si-LK",
        "modality": "text",
        "license": "cc-by",
        "commercial_use": "allowed_with_attribution",
        "restrictions": ["Attribution required", "Review underlying platform terms and privacy implications"],
        "evidence_level": "publisher_license_statement",
        "priority": "low",
        "notes": "The repository README states both Corpus-Alpha and Corpus-Sinhala-Redux were deprecated and removed from public access. The repository remains public, but it currently exposes only stopwords.txt; do not plan ingestion of the corpus files unless the dataset owners restore access and confirm current terms. The repository describes the work as CC BY 4.0, but that does not make removed corpus files available.",
    },
    {
        "source_id": "openslr-slr52-sinhala",
        "availability_status": "catalog_and_transcript_tsv_available",
        "evidence_checked_at": "2026-12-24",
        "utterance_count_approx": 185000,
        "license_version": "CC BY-SA 4.0",
        "title": "OpenSLR SLR52 Large Sinhala ASR Training Dataset",
        "url": "https://openslr.org/52/",
        "evidence_url": "https://openslr.org/52/",
        "language": "si-LK",
        "modality": "audio_and_transcripts",
        "license": "cc-by-sa",
        "commercial_use": "allowed_with_share_alike_and_attribution",
        "restrictions": ["Attribution required", "Share-alike obligations require legal review", "Audio and speaker metadata require privacy review"],
        "evidence_level": "dataset_catalog_license_statement",
        "priority": "medium",
        "notes": "OpenSLR lists approximately 185K Sinhala utterances and provides a transcript TSV plus audio archives. The TSV can support a text-only candidate workflow, but speaker identifiers/metadata, transcription quality, provenance and CC BY-SA 4.0 obligations still require human review. No files have been downloaded.",
    },
    {
        "source_id": "mozilla-common-voice-spontaneous-sinhala-6",
        "availability_status": "available_but_not_text_training_ready",
        "evidence_checked_at": "2026-12-24",
        "clip_count": 59,
        "validated_transcriptions": 0,
        "pending_transcriptions": 1,
        "untranscribed_clips": 58,
        "speaker_count": 1,
        "validated_audio_hours": 0.0,
        "title": "Common Voice Spontaneous Speech 6.0 - Sinhala",
        "url": "https://mozilladatacollective.com/datasets/cmxnwf9ys00dj07o09w3nyjcg",
        "evidence_url": "https://mozilladatacollective.com/datasets/cmxnwf9ys00dj07o09w3nyjcg",
        "language": "si-LK",
        "modality": "audio_and_transcripts",
        "license": "cc0",
        "commercial_use": "allowed_with_dataset_restrictions",
        "restrictions": ["Do not attempt to identify speakers", "Do not clone or imitate voices", "Do not re-host or re-share the dataset", "Review demographic fields and privacy before processing"],
        "evidence_level": "dataset_steward_license_statement",
        "priority": "medium",
        "notes": "The 2026-12-14 release page reports 59 clips (0.4 hours) from one speaker, zero validated transcriptions, one pending transcription and 58 untranscribed clips. It is not currently a useful Sinhala text-training corpus. CC0 does not remove the explicit no-speaker-identification, no-voice-cloning and no-rehosting restrictions. Reassess only for a future, tightly scoped ASR task.",
    },
    {
        "source_id": "wikimedia-sinhala-wikipedia-current-dump",
        "availability_status": "legacy_dump_endpoint_migration_required",
        "evidence_checked_at": "2026-12-24",
        "replacement_export_status": "rollout_delayed_safety_buffer",
        "title": "Sinhala Wikipedia current-content dump",
        "url": "https://dumps.wikimedia.org/other/mediawiki_content_current/siwiki/",
        "evidence_url": "https://meta.wikimedia.org/wiki/Data_dumps",
        "language": "si-LK",
        "modality": "text",
        "license": "cc-by-sa",
        "license_version": "CC BY-SA 4.0 for new edits; historical revisions may carry earlier compatible terms",
        "commercial_use": "allowed_with_share_alike_and_attribution",
        "restrictions": [
            "Attribution and share-alike obligations must be reviewed for the intended model and product",
            "Preserve page and revision provenance where available",
            "Exclude non-text media and independently check page-level notices or imported content",
            "Review privacy and personal information before training"
        ],
        "evidence_level": "wikimedia_policy_and_dump_documentation",
        "priority": "medium",
        "notes": "Wikimedia says dumps are free to download and reuse and produced monthly, but its current Data dumps notice says legacy content dumps were deprecated in January 2026 and are scheduled to sunset by January 2027; replacement MediaWiki Content File Exports are delayed. Confirm the current siwiki endpoint and format before any download. This is not a conversational corpus; preserve revision-level provenance and check page notices, imported content, privacy and attribution/share-alike obligations.",
    },
    {
        "source_id": "sinhala-1.5b-mixed-corpus",
        "title": "Sinhala-1.5B Corpus",
        "url": "https://huggingface.co/datasets/sinhala-nlp/sinhala-1.5B-corpus",
        "evidence_url": "https://huggingface.co/datasets/sinhala-nlp/sinhala-1.5B-corpus",
        "language": "si-LK",
        "modality": "text",
        "license": "mixed",
        "commercial_use": "mixed_component_licences",
        "restrictions": ["Contains CC BY-NC-SA material", "Component-level licence tracking is mandatory", "Do not treat the aggregate as a single commercially reusable licence"],
        "evidence_level": "dataset_card_component_licences",
        "priority": "low",
        "notes": "Useful source map for identifying component corpora; do not ingest the aggregate as one commercial training set.",
    },
    {
        "source_id": "sl-parliamentary-hansard-17-26",
        "availability_status": "public_dataset_card_claims_apache_2_0_pending_source_rights_review",
        "evidence_checked_at": "2026-12-24",
        "row_count_reported": 19699,
        "title": "Sri Lanka Parliamentary Hansard (2017-2026)",
        "url": "https://huggingface.co/datasets/sl-parliamentary-nlp/sl-parliamentary-hansard-17-26",
        "evidence_url": "https://huggingface.co/datasets/sl-parliamentary-nlp/sl-parliamentary-hansard-17-26",
        "upstream_source_url": "https://www.parliament.lk/en/business-of-parliament/hansards",
        "language": "multilingual-si-ta-en",
        "modality": "text",
        "license": "apache-2.0",
        "license_version": "Apache-2.0 claimed by dataset card; no separate LICENSE file observed in repository listing",
        "commercial_use": "hold_pending_underlying_hansard_rights_and_license_scope_review",
        "restrictions": [
            "Do not add Apache-2.0 to the production corpus allowlist until licence scope and provenance are independently verified",
            "Confirm the dataset publisher has authority to license underlying Hansard text",
            "Review parliamentary source terms, copyright/database rights and model-training scope",
            "Review named speaker metadata and political-content risks",
            "Do not use for political stance, legal, electoral or policy decisions without source verification"
        ],
        "evidence_level": "dataset_card_license_claim_and_declared_public_hansard_provenance",
        "priority": "high_for_bounded_pilot_after_rights_review",
        "notes": "The Hugging Face dataset card declares Apache-2.0 and reports 19,699 rows of Sinhala, Tamil, English and code-mixed parliamentary speeches from 2017-2026. It identifies the Parliament Hansard archive as the underlying source and includes speaker names. The visible repository listing contains README.md, .gitattributes and Parquet data but no separate LICENSE file. A dataset-card licence label alone does not establish the publisher's authority to relicense all underlying official Hansard content. Candidate only: rights_verified=false, privacy_review=false, training_eligible=false. No data downloaded or used for training.",
    },
    {
        "source_id": "ldc-lorelei-sinhala-2025",
        "title": "LORELEI Sinhala Incident Language Pack",
        "url": "https://catalog.ldc.upenn.edu/LDC2025T17",
        "evidence_url": "https://catalog.ldc.upenn.edu/LDC2025T17",
        "language": "si-LK",
        "modality": "text_and_annotations",
        "license": "restricted_agreement",
        "commercial_use": "unknown_until_contract_review",
        "restrictions": ["LDC user agreement applies", "Subscription or membership access may be required", "Obtain and review contract before any use"],
        "evidence_level": "catalog_access_terms",
        "priority": "low",
        "notes": "Substantial resource but not an open dataset; exclude until contract permissions are confirmed.",
    },
]


def discover_sources(*, commercial_only=False, modality=None, output_path=None):
    """Return curated Sinhala source candidates; never asserts rights are verified."""
    candidates = []
    excluded = []
    for item in SOURCE_CATALOG:
        record = dict(item)
        record["rights_verified"] = False
        record["privacy_review"] = False
        record["training_eligible"] = False
        record["review_status"] = "candidate_requires_human_review"
        record["approval_required"] = True
        if modality and modality not in {"any", record["modality"]}:
            continue
        if record.get("availability_status") == "corpus_files_removed_from_public_access":
            excluded.append({"source_id": record["source_id"], "reason": "corpus files removed from public access"})
            continue
        if commercial_only and record["commercial_use"] not in {
            "allowed_with_attribution",
            "allowed_with_share_alike_and_attribution",
            "allowed_with_dataset_restrictions",
        }:
            excluded.append({"source_id": record["source_id"], "reason": record["commercial_use"]})
            continue
        candidates.append(record)
    result = {
        "status": "completed",
        "catalog_version": 3,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "excluded": excluded,
        "notice": "Discovery is metadata-only. No source has been fetched, rights-verified, privacy-approved, or admitted to training.",
    }
    if output_path:
        result["output_write"] = write_json_new(output_path, result)
    return result
