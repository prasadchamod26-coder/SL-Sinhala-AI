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
        "source_id": "serendip-cpt-sinhala",
        "availability_status": "public_huggingface_dataset_viewer_available",
        "evidence_checked_at": "2026-12-24",
        "reported_rows_in_card": 23449473,
        "viewer_rows_visible": 13100000,
        "reported_storage": "21.6 GB",
        "title": "Serendib LLM CPT Sinhala Corpus",
        "url": "https://huggingface.co/datasets/Chamaka8/serendip-cpt-sinhala",
        "evidence_url": "https://huggingface.co/datasets/Chamaka8/serendip-cpt-sinhala",
        "language": "si-LK",
        "modality": "text",
        "license": "cc-by",
        "license_version": "CC BY 4.0 declared on Hugging Face dataset page",
        "commercial_use": "claimed_allowed_with_attribution_pending_component_rights_review",
        "restrictions": [
            "Verify rights for each upstream source and whether CC BY 4.0 covers the full compiled content",
            "Resolve discrepancy between dataset-card total and current viewer row count",
            "Review source composition, personal data and news-content copyright"
        ],
        "evidence_level": "dataset_page_license_and_viewer_metadata",
        "priority": "high",
        "notes": "Hugging Face page declares CC BY 4.0. Dataset description reports 23,449,223 training documents, while the live viewer shows approximately 13.1M rows. Dataset card also describes the corpus as used for Sinhala continual pretraining. Treat as a major candidate, not approved data, until component provenance, rights scope, row-count discrepancy and privacy are reviewed.",
    },
    {
        "source_id": "sinhala-nlp-sinhala-corpus",
        "availability_status": "public_viewer_no_dataset_card_or_license_declaration_found",
        "evidence_checked_at": "2026-12-24",
        "estimated_rows": 2304482,
        "reported_storage": "23.6 GB",
        "title": "Sinhala-Corpus",
        "url": "https://huggingface.co/datasets/sinhala-nlp/Sinhala-Corpus",
        "evidence_url": "https://huggingface.co/datasets/sinhala-nlp/Sinhala-Corpus",
        "language": "si-LK",
        "modality": "text",
        "license": "unknown_not_declared",
        "commercial_use": "unknown_hold",
        "restrictions": [
            "No dataset card or explicit licence declaration found on the inspected page",
            "Visible samples include mixed-quality Sinhala and non-Sinhala text",
            "Source provenance and rights must be obtained from publisher"
        ],
        "evidence_level": "dataset_viewer_metadata_only",
        "priority": "medium_for_source_clarification",
        "notes": "Hugging Face viewer estimates 2,304,482 rows and 23.6 GB. The source field shown in samples includes hplt_2, and some visible text is not Sinhala. No licence or dataset card was visible in the inspected page; do not assume the underlying HPLT component licence resolves the complete dataset.",
    },
    {
        "source_id": "sinhala-nlp-nsina",
        "availability_status": "public_repository_access_requires_accepting_conditions",
        "evidence_checked_at": "2026-12-24",
        "article_count": 506932,
        "title": "NSINA - A News Corpus for Sinhala",
        "url": "https://huggingface.co/datasets/sinhala-nlp/NSINA",
        "evidence_url": "https://huggingface.co/datasets/sinhala-nlp/NSINA",
        "upstream_source_url": "https://github.com/Sinhala-NLP/NSINA",
        "language": "si-LK",
        "modality": "text",
        "license": "cc-by-sa",
        "license_version": "CC BY-SA 4.0 declared by dataset card",
        "commercial_use": "hold_pending_publisher_conditions_and_underlying_news_rights_review",
        "restrictions": [
            "Dataset requires acceptance of access conditions",
            "Review rights for articles from ten separate news publishers",
            "Confirm attribution/share-alike and model-training scope",
            "News text may contain personal information and third-party content"
        ],
        "evidence_level": "dataset_card_license_and_source_breakdown",
        "priority": "high",
        "notes": "Dataset card reports 506,932 articles from ten Sri Lankan news sites and declares CC BY-SA 4.0, but access requires accepting conditions. Underlying publisher rights and terms for all ten sources must be checked individually before training.",
    },
    {
        "source_id": "minuri-diverse-sinhala-dataset",
        "availability_status": "public_dataset_page_and_pipeline_description_available",
        "evidence_checked_at": "2026-12-24",
        "high_confidence_rows": 7706748,
        "near_deduplicated_rows": 12381586,
        "title": "Diverse Sinhala Dataset",
        "url": "https://huggingface.co/datasets/Minuri/diverse_sinhala_dataset",
        "evidence_url": "https://huggingface.co/datasets/Minuri/diverse_sinhala_dataset",
        "language": "si-LK",
        "modality": "text",
        "license": "cc-by-sa",
        "license_version": "CC BY-SA 4.0 declared on dataset page",
        "commercial_use": "hold_pending_component_level_rights_review",
        "restrictions": [
            "Four upstream sources: MADLAD-400, CulturaX, NSINA and Wikipedia",
            "Confirm licence compatibility and provenance per component",
            "Domain classification is model-predicted and not ground truth"
        ],
        "evidence_level": "dataset_card_pipeline_and_component_listing",
        "priority": "high",
        "notes": "Dataset card describes 12,381,586 near-deduplicated sentences and 7,706,748 high-confidence domain-classified sentences. It declares CC BY-SA 4.0. Because it combines four upstream corpora, review component-level terms and rights rather than relying only on the aggregate label.",
    },
    {
        "source_id": "heymeowcat-sinhala-commons",
        "availability_status": "public_dataset_page_and_viewer_available",
        "evidence_checked_at": "2026-12-24",
        "conversation_rows_reported": 280000,
        "title": "Sinhala Commons",
        "url": "https://huggingface.co/datasets/heymeowcat/sinhala-commons",
        "evidence_url": "https://huggingface.co/datasets/heymeowcat/sinhala-commons",
        "language": "multilingual-si-ta-en",
        "modality": "text_conversations",
        "license": "mixed",
        "commercial_use": "unknown_hold_component_and_conversation_rights_review",
        "restrictions": [
            "Mixed licence; inspect every source component",
            "Conversation/instruction records may derive from third-party datasets",
            "Verify source provenance, attribution, personal data and redistribution rights"
        ],
        "evidence_level": "dataset_card_and_viewer_metadata",
        "priority": "medium",
        "notes": "Hugging Face viewer shows approximately 280K conversation rows and human/gpt turn structure, with Sinhala, Tamil and English. The card claims a much larger 42.35M-sentence corpus, so reconcile visible subsets and total corpus claims. Mixed licence means no blanket commercial training permission.",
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
        "catalog_version": 4,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "excluded": excluded,
        "notice": "Discovery is metadata-only. No source has been fetched, rights-verified, privacy-approved, or admitted to training.",
    }
    if output_path:
        result["output_write"] = write_json_new(output_path, result)
    return result
