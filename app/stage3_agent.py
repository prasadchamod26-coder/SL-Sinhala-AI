"""Autonomous Stage 3 coordinator: contact research, request queue and approval intake.

This module automates evidence gathering and workflow coordination. It never sends
messages, treats an email reply as legal approval, or authorizes collection by itself.
"""
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from app.approval_workflow import run_approval_workflow

MAX_PAGE_BYTES = 512_000
TIMEOUT_SECONDS = 10
CONTACT_PATHS = ("/contact", "/contact-us", "/about", "/about-us", "/")
EMAIL_RE = re.compile(r"(?i)(?<![\\w.+-])[\\w.+-]+@[a-z0-9.-]+\\.[a-z]{2,}(?![\\w.-])")


class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.links = []

    def handle_data(self, data):
        if data and data.strip():
            self.text.append(data.strip())

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            values = dict(attrs)
            href = values.get("href", "")
            if href:
                self.links.append(href)


def _read_registry(path):
    target = Path(path)
    if target.is_symlink():
        raise ValueError("refusing symlink registry")
    if not target.is_file():
        return []
    rows = []
    for number, line in enumerate(target.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or not row.get("url"):
            raise ValueError("invalid source registry row %d" % number)
        rows.append(row)
    return rows


def _safe_source_url(value):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("source URL must be HTTPS")
    if parsed.port not in (None, 443):
        raise ValueError("non-standard source port is not allowed")
    return parsed


def _fetch_contact_page(url, expected_host):
    request = Request(url, headers={"User-Agent": "SL-Sinhala-AI/0.1 (contact research)",
                                    "Accept": "text/html"})
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            final = urlsplit(response.geturl())
            if final.scheme != "https" or final.hostname != expected_host:
                return None, "cross_host_redirect_blocked"
            content_type = response.headers.get("Content-Type", "").lower()
            if "text/html" not in content_type:
                return None, "not_html"
            raw = response.read(MAX_PAGE_BYTES + 1)
            if len(raw) > MAX_PAGE_BYTES:
                return None, "page_too_large"
            return raw.decode("utf-8", errors="replace"), None
    except (HTTPError, URLError, TimeoutError, OSError):
        return None, "page_unavailable"


def research_public_contacts(source):
    """Find possible public contact details; all findings remain unverified leads."""
    parsed = _safe_source_url(source.get("url", ""))
    host = parsed.hostname.lower()
    base = parsed.scheme + "://" + parsed.netloc
    candidates = []
    evidence = []
    errors = []
    for path in CONTACT_PATHS:
        page_url = urljoin(base, path)
        html, error = _fetch_contact_page(page_url, host)
        if error:
            errors.append({"url": page_url, "reason": error})
            continue
        parser = _PageParser()
        parser.feed(html)
        emails = sorted(set(EMAIL_RE.findall(html)))
        for email in emails:
            candidates.append(email)
            evidence.append(page_url)
        for href in parser.links:
            target = urlsplit(urljoin(page_url, href))
            if target.scheme == "https" and target.hostname == host and any(
                token in (target.path + " " + target.query).lower()
                for token in ("contact", "about", "privacy", "legal")
            ):
                evidence.append(target.geturl())
    unique_emails = sorted(set(candidates))
    return {
        "source_id": source.get("source_id") or source.get("url"),
        "source_url": source.get("url"),
        "owner_name": source.get("source_owner") or "",
        "possible_contact_emails": unique_emails,
        "contact_evidence_urls": sorted(set(evidence)),
        "contact_verified_by_human": False,
        "research_errors": errors,
        "status": "contact_leads_found" if unique_emails else "contact_not_found",
        "notice": "Public-page matches are unverified leads, not proof of ownership or authority.",
    }


def build_stage3_agent_packet(registry_path, output_dir="reports/stage3-agent"):
    """Create contact dossiers and unsent permission-request drafts for every source."""
    rows = _read_registry(registry_path)
    target = Path(output_dir)
    if target.is_symlink():
        raise ValueError("refusing symlink output directory")
    target.mkdir(parents=True, exist_ok=True)
    dossiers = []
    for row in rows:
        dossier = research_public_contacts(row)
        dossier_path = target / (re.sub(r"[^a-zA-Z0-9_-]", "_", str(dossier["source_id"]))[:100] + ".json")
        if dossier_path.is_symlink():
            raise ValueError("refusing symlink dossier")
        dossier_path.write_text(json.dumps(dossier, ensure_ascii=False, indent=2) + "\\n",
                                encoding="utf-8")
        drafts = []
        # No recipient is selected until a person verifies the rightsholder contact.
        for email in dossier["possible_contact_emails"]:
            drafts.append({
                "to": email,
                "subject": "Permission inquiry: %s for SL-Sinhala-AI" % (row.get("title") or "Sinhala resource"),
                "body": (
                    "Hello,\\n\\nI am developing SL-Sinhala-AI, an independent Sinhala-language AI project. "
                    "Please confirm whether you own or control the rights to this exact resource and whether "
                    "commercial AI training is permitted. Please specify licence, scope, attribution, retention, "
                    "privacy, consent, deletion and redistribution conditions.\\n\\n"
                    "No material will be downloaded or used for training unless the relevant rights and privacy "
                    "requirements are confirmed in writing. This inquiry accepts no fee or contract.\\n\\nThank you."
                ),
                "source_id": dossier["source_id"],
                "contact_evidence_urls": dossier["contact_evidence_urls"],
                "status": "draft_only_not_sent",
                "send_authorized": False,
            })
        dossiers.append({"source_id": dossier["source_id"], "contact_status": dossier["status"],
                         "possible_contact_count": len(dossier["possible_contact_emails"]),
                         "drafts": drafts, "dossier": str(dossier_path)})
    report = {
        "schema_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "completed",
        "source_count": len(rows),
        "sources": dossiers,
        "emails_sent": 0,
        "approvals_granted": 0,
        "notice": "Contact discovery and draft preparation only. Human contact verification and explicit send authorization remain required.",
    }
    report_path = target / "stage3-agent-latest.json"
    if report_path.is_symlink():
        raise ValueError("refusing symlink report")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n",
                           encoding="utf-8")
    return report


def run_stage3_agent(registry_path="data/research/source-registry.jsonl",
                     output_dir="reports/stage3-agent", **approval_options):
    """Refresh contact research, then process the approval inbox and resume if eligible."""
    packet = build_stage3_agent_packet(registry_path, output_dir)
    approval = run_approval_workflow(registry_path=registry_path, **approval_options)
    return {
        "status": "completed",
        "contact_research": packet,
        "approval_monitor": approval,
        "automatic_resume": approval.get("automatic_resume") is True,
        "notice": "The agent re-checks local approval evidence each run. A persistent email watcher requires an explicitly configured authenticated inbox adapter and scheduler.",
    }
