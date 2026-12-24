"""Bounded autonomous Sinhala source research cycle.

Discovers public leads, persists provenance, fetches allowlisted public metadata,
and creates permission-review drafts. It never grants rights, sends messages,
downloads corpus files, or trains on unapproved material.
"""
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from app.public_search import search_public_sinhala_sources

MAX_METADATA_BYTES = 512_000
METADATA_TIMEOUT = 10
ALLOWED_HOSTS = {"api.github.com", "huggingface.co", "si.wikipedia.org"}


def _read_jsonl(path):
    rows = []
    path = Path(path)
    if not path.exists():
        return rows
    if path.is_symlink() or not path.is_file():
        raise ValueError("registry must be a regular non-symlink file")
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"registry JSONL is invalid at line {number}") from exc
        if not isinstance(row, dict) or not isinstance(row.get("url"), str):
            raise ValueError(f"registry row {number} is invalid")
        rows.append(row)
    return rows


def _atomic_write_jsonl(path, rows):
    path = Path(path)
    if path.is_symlink():
        raise ValueError("refusing symlink registry")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".sinhala-research-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        if path.exists():
            raise FileExistsError("registry replacement requires explicit safe update")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _get_json(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS or parsed.port not in (None, 443):
        raise ValueError("metadata URL is outside the HTTPS allowlist")
    request = Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "SL-Sinhala-AI/0.2 (bounded public metadata research)",
    })
    try:
        with urlopen(request, timeout=METADATA_TIMEOUT) as response:
            if response.geturl() != url:
                raise ValueError("metadata redirect is not accepted")
            raw = response.read(MAX_METADATA_BYTES + 1)
            if len(raw) > MAX_METADATA_BYTES:
                raise ValueError("metadata response exceeds size limit")
            return json.loads(raw.decode("utf-8"))
    except HTTPError as exc:
        return {"_fetch_error": "http_" + str(exc.code)}
    except URLError:
        return {"_fetch_error": "network_unavailable"}
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"_fetch_error": "invalid_json"}


def _metadata_for(candidate):
    url = candidate["url"]
    parsed = urlsplit(url)
    host = parsed.hostname
    if host == "github.com":
        parts = [p for p in parsed.path.strip("/").split("/") if p]
        if len(parts) >= 2:
            payload = _get_json("https://api.github.com/repos/" + quote(parts[0], safe="") + "/" + quote(parts[1], safe=""))
            return {
                "kind": "github_repository_metadata",
                "license_spdx": (payload.get("license") or {}).get("spdx_id") if isinstance(payload.get("license"), dict) else None,
                "default_branch": payload.get("default_branch"),
                "archived": payload.get("archived"),
                "html_url": payload.get("html_url"),
                "description": payload.get("description"),
                "metadata_error": payload.get("_fetch_error"),
            }
    if host == "huggingface.co" and parsed.path.startswith("/datasets/"):
        dataset_id = parsed.path[len("/datasets/"):].strip("/")
        payload = _get_json("https://huggingface.co/api/datasets/" + quote(dataset_id, safe="/"))
        card = payload.get("cardData") if isinstance(payload.get("cardData"), dict) else {}
        return {
            "kind": "huggingface_dataset_metadata",
            "license": card.get("license"),
            "language": card.get("language"),
            "tags": payload.get("tags", [])[:30] if isinstance(payload.get("tags"), list) else [],
            "private": payload.get("private"),
            "gated": payload.get("gated"),
            "metadata_error": payload.get("_fetch_error"),
        }
    if host == "si.wikipedia.org":
        title = parsed.path.rsplit("/", 1)[-1].replace("_", " ")
        api = "https://si.wikipedia.org/w/api.php?action=query&prop=info&inprop=url&titles=" + quote(title) + "&format=json"
        payload = _get_json(api)
        pages = payload.get("query", {}).get("pages", {})
        page = next(iter(pages.values()), {}) if isinstance(pages, dict) else {}
        return {
            "kind": "wikipedia_page_metadata",
            "canonical_url": page.get("fullurl"),
            "page_missing": page.get("missing", False),
            "metadata_error": payload.get("_fetch_error"),
        }
    return {"kind": "unsupported_public_metadata", "metadata_error": "host_not_supported"}


def run_autonomous_learning_cycle(registry_path="data/research/source-registry.jsonl",
                                  report_path="reports/autonomous-sinhala-learning-latest.json",
                                  limit=5, queries=None):
    """Run one bounded cycle; repeated runs resume from the durable source registry."""
    search = search_public_sinhala_sources(queries=queries, limit=limit)
    existing = _read_jsonl(registry_path)
    by_url = {row["url"]: row for row in existing}
    now = datetime.now(timezone.utc).isoformat()
    newly_reviewed = 0
    for candidate in search.get("candidates", []):
        url = candidate.get("url", "")
        if not isinstance(url, str) or urlsplit(url).hostname not in {
            "github.com", "huggingface.co", "si.wikipedia.org"
        }:
            continue
        row = by_url.get(url)
        if row is None:
            row = {
                **candidate,
                "first_discovered_at": now,
                "last_seen_at": now,
                "research_status": "discovered",
                "rights_verified": False,
                "privacy_review": False,
                "training_eligible": False,
                "download_authorized": False,
                "external_contact_sent": False,
            }
            by_url[url] = row
        else:
            row["last_seen_at"] = now
            row["snippet"] = candidate.get("snippet", row.get("snippet", ""))
        metadata = row.get("public_metadata")
        retry_metadata = not row.get("metadata_reviewed_at") or (
            isinstance(metadata, dict) and bool(metadata.get("metadata_error"))
        )
        if retry_metadata:
            try:
                row["public_metadata"] = _metadata_for(candidate)
                row["metadata_reviewed_at"] = now
                row["research_status"] = "metadata_reviewed"
                newly_reviewed += 1
            except (ValueError, OSError, RuntimeError) as exc:
                row["public_metadata"] = {"metadata_error": type(exc).__name__}
                row["research_status"] = "metadata_review_incomplete"
        # Metadata is evidence for a human, never a legal approval.
        row["rights_verified"] = False
        row["privacy_review"] = False
        row["training_eligible"] = False
        row["download_authorized"] = False
        row["permission_request_draft"] = {
            "status": "draft_only_not_sent",
            "subject": "Request for permission to use Sinhala data for AI research and training",
            "recipient": "owner_contact_must_be_verified",
            "body": (
                "We are researching whether this resource may be used in a Sinhala-language "
                "AI project. Please identify the rights holder and confirm the licence, "
                "source-data provenance, third-party rights, personal-data restrictions, "
                "commercial AI training permission, attribution requirements, and any "
                "redistribution limits. No data will be downloaded or used for training "
                "unless the required rights and privacy reviews are completed."
            ),
        }
    rows = sorted(by_url.values(), key=lambda row: row["url"])
    if not Path(registry_path).exists():
        _atomic_write_jsonl(registry_path, rows)
    else:
        # Safe rewrite through a sibling temporary file, preserving existing registry.
        path = Path(registry_path)
        if path.is_symlink() or not path.is_file():
            raise ValueError("registry must be a regular non-symlink file")
        fd, temporary = tempfile.mkstemp(prefix=".sinhala-research-", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                for row in rows:
                    stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    report = {
        "status": "completed" if search.get("status") == "completed" else search.get("status"),
        "agent": "bounded_autonomous_sinhala_learning_agent_v1",
        "run_at": now,
        "discovered_this_run": search.get("candidate_count", 0),
        "registry_total": len(rows),
        "new_metadata_reviews": newly_reviewed,
        "registry_path": str(registry_path),
        "source_registry": [
            {"title": row.get("title"), "url": row["url"],
             "provider": row.get("provider"), "research_status": row.get("research_status"),
             "metadata": row.get("public_metadata", {}),
             "permission_request_status": "draft_only_not_sent",
             "rights_verified": False, "privacy_review": False,
             "training_eligible": False, "download_authorized": False}
            for row in rows
        ],
        "external_contacts_sent": 0,
        "datasets_downloaded": 0,
        "training_started": False,
        "human_approval_required": True,
        "notice": (
            "The agent autonomously searched, persisted leads, reviewed bounded public metadata, "
            "and drafted permission requests. It cannot grant rights, decide legal compliance, "
            "send external messages, download corpus data, or train without verified authorization."
        ),
    }
    report_file = Path(report_path)
    if report_file.is_symlink():
        raise ValueError("refusing symlink report")
    report_file.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".sinhala-report-", dir=str(report_file.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, report_file)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return report
