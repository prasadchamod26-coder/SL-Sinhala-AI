"""Curated, evidence-linked Sinhala data-source discovery (metadata only).

This module does not crawl, download, approve rights, or mark any source training-ready.
Every result remains a candidate for human licence, privacy, quality and provenance review.
"""
import json
from pathlib import Path

SOURCE_CATALOG = [
    {
        "source_id": "lirneasia-facebook-decade-corpora",
        "title": "Sinhala Language Corpora and Stopwords from a Decade of Sri Lankan Facebook",
        "url": "https://github.com/LIRNEasia/FacebookDecadeCorpora",
        "evidence_url": "https://lirneasia.net/2020/07/sinhala-language-corpora-and-stopwords-from-a-decade-of-sri-lankan-facebook/",
        "language": "si-LK",
        "modality": "text",
        "license": "cc-by",
        "commercial_use": "allowed_with_attribution",
        "restrictions": ["Attribution required", "Review underlying platform terms and privacy implications"],
        "evidence_level": "publisher_license_statement",
        "priority": "high",
        "notes": "Colloquial Sinhala corpus derived from public Facebook pages; inspect provenance and privacy before use.",
    },
    {
        "source_id": "openslr-slr52-sinhala",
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
        "notes": "Large Sinhala speech corpus; useful for future speech capabilities, not a plain-text corpus without transcript extraction and review.",
    },
    {
        "source_id": "mozilla-common-voice-spontaneous-sinhala-6",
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
        "notes": "Speech data with Sinhala transcriptions; restrictions make it unsuitable for unrestricted text-corpus redistribution.",
    },
    {
        "source_id": "wikimedia-sinhala-wikipedia-current-dump",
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
        "notes": "Official monthly per-wiki content export. Useful Sinhala encyclopedic text, but not a conversational corpus; no download or training approval is implied. Obtain current dump checksum and page-level provenance before ingestion.",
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
        "catalog_version": 1,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "excluded": excluded,
        "notice": "Discovery is metadata-only. No source has been fetched, rights-verified, privacy-approved, or admitted to training.",
    }
    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result["output_path"] = str(path)
    return result
