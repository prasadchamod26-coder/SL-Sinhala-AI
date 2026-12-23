"""Bounded, provenance-first public web research for the Sinhala AI project.

This module fetches only explicitly supplied HTTPS URLs on an operator allowlist.
It never follows redirects, executes page scripts, crawls links, or feeds text to training.
"""
import hashlib
import html
import ipaddress
import json
import socket
import urllib.error
import urllib.parse
import urllib.robotparser
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

MAX_PAGE_BYTES = 1_000_000
MAX_EXTRACTED_CHARS = 50_000
USER_AGENT = "SLSinhalaAIResearchBot/0.1 (+https://github.com/prasadchamod26-coder/SL-Sinhala-AI)"


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Prevent urllib from contacting redirect destinations."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _TextExtractor(HTMLParser):
    BLOCKED = {"script", "style", "noscript", "svg", "canvas", "template"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.blocked = 0
        self.title_parts = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCKED:
            self.blocked += 1
        elif tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag in self.BLOCKED and self.blocked:
            self.blocked -= 1
        elif tag == "title":
            self.in_title = False
        elif tag in {"p", "div", "br", "li", "h1", "h2", "h3", "section"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.blocked:
            return
        value = " ".join(data.split())
        if not value:
            return
        if self.in_title:
            self.title_parts.append(value)
        self.parts.append(value)


def _normalise_host(host):
    return (host or "").rstrip(".").lower()


def validate_source(source, allowed_hosts):
    if not isinstance(source, dict):
        raise ValueError("each source must be a JSON object")
    required = ("source_id", "url", "title", "license", "rights_verified", "rights_evidence", "privacy_review", "privacy_notes", "human_reviewer", "rights_reviewed_at", "privacy_reviewed_at")
    missing = [key for key in required if key not in source]
    if missing:
        raise ValueError("missing source metadata: " + ", ".join(missing))
    parsed = urllib.parse.urlsplit(source["url"])
    host = _normalise_host(parsed.hostname)
    allowed = {_normalise_host(item) for item in allowed_hosts}
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        raise ValueError("only credential-free HTTPS URLs are allowed")
    if parsed.port not in (None, 443):
        raise ValueError("non-standard URL ports are blocked")
    if host not in allowed:
        raise ValueError("URL host is not on the explicit allowlist")
    if source["rights_verified"] is not True:
        raise ValueError("usage rights have not been independently verified")
    if not isinstance(source["rights_evidence"], str) or not source["rights_evidence"].strip():
        raise ValueError("rights_evidence must contain an auditable reference")
    if source["privacy_review"] is not True:
        raise ValueError("privacy review has not been approved")
    if not isinstance(source["privacy_notes"], str) or not source["privacy_notes"].strip():
        raise ValueError("privacy_notes must contain a review rationale")
    if not isinstance(source["source_id"], str) or not source["source_id"].strip():
        raise ValueError("source_id must be a non-empty string")
    if not isinstance(source["title"], str) or not source["title"].strip():
        raise ValueError("title must be a non-empty string")
    if not isinstance(source["license"], str) or not source["license"].strip():
        raise ValueError("license must be explicitly recorded")
    reviewer = source["human_reviewer"]
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError("human_reviewer must identify the reviewer")
    for field in ("rights_reviewed_at", "privacy_reviewed_at"):
        value = source[field]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a timezone-aware ISO-8601 timestamp")
        try:
            reviewed_at = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"{field} must be a timezone-aware ISO-8601 timestamp") from exc
        if reviewed_at.tzinfo is None or reviewed_at.utcoffset() is None:
            raise ValueError(f"{field} must include a timezone offset")
    return parsed, host


def _reject_private_resolution(host):
    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError("could not resolve source host") from exc
    if not addresses:
        raise ValueError("source host has no DNS addresses")
    for item in addresses:
        address = ipaddress.ip_address(item[4][0])
        if not address.is_global:
            raise ValueError("private, loopback, link-local or reserved destinations are blocked")


def _request(url, timeout=12):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,text/plain;q=0.9"})
    opener = urllib.request.build_opener(_NoRedirectHandler(), urllib.request.HTTPHandler(), urllib.request.HTTPSHandler())
    try:
        response = opener.open(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        raise ValueError(f"source returned HTTP {exc.code}") from exc
    if response.geturl() != url:
        response.close()
        raise ValueError("redirects are blocked; review the destination and add it explicitly")
    return response


def _robots_allows(url):
    parsed = urllib.parse.urlsplit(url)
    robots_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, "/robots.txt", "", ""))
    parser = urllib.robotparser.RobotFileParser()
    parser.set_url(robots_url)
    try:
        with _request(robots_url) as response:
            raw = response.read(256_000)
        parser.parse(raw.decode("utf-8", errors="replace").splitlines())
    except (OSError, ValueError, urllib.error.URLError):
        return False
    return parser.can_fetch(USER_AGENT, url)


def fetch_public_page(url, *, max_bytes=MAX_PAGE_BYTES, timeout=12):
    parsed = urllib.parse.urlsplit(url)
    host = _normalise_host(parsed.hostname)
    _reject_private_resolution(host)
    if not _robots_allows(url):
        raise ValueError("robots.txt disallows access or could not be checked")
    with _request(url, timeout=timeout) as response:
        content_type = response.headers.get_content_type()
        if content_type not in {"text/html", "text/plain"}:
            raise ValueError("only text/html and text/plain responses are accepted")
        raw = response.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError("source page exceeds the configured byte limit")
    charset = response.headers.get_content_charset() if hasattr(response, "headers") else None
    decoded = raw.decode(charset or "utf-8", errors="replace")
    if content_type == "text/plain":
        title = ""
        text = decoded
    else:
        parser = _TextExtractor()
        parser.feed(decoded)
        title = " ".join(parser.title_parts)
        text = " ".join(" ".join(parser.parts).split())
    text = html.unescape(text)[:MAX_EXTRACTED_CHARS]
    if not text.strip():
        raise ValueError("no readable page text was extracted")
    return {"page_title": title, "text": text, "content_type": content_type,
            "content_sha256": hashlib.sha256(raw).hexdigest(), "bytes_read": len(raw)}


def research_sources(input_path, output_dir, allowed_hosts):
    input_path, output_dir = Path(input_path), Path(output_dir)
    if not input_path.is_file():
        return {"status": "blocked", "reason": "source manifest does not exist"}
    sources, errors = [], []
    for line_number, line in enumerate(input_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            source = json.loads(line)
            validate_source(source, allowed_hosts)
            sources.append(source)
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            errors.append({"line": line_number, "reason": str(exc)})
    if errors:
        return {"status": "rejected", "errors": errors, "fetched": 0}
    if not sources:
        return {"status": "blocked", "reason": "source manifest contains no sources"}
    output_dir.mkdir(parents=True, exist_ok=True)
    records, fetch_errors = [], []
    for source in sources:
        try:
            page = fetch_public_page(source["url"])
            record = {
                "source_id": source["source_id"],
                "url": source["url"],
                "declared_title": source["title"],
                "page_title": page["page_title"],
                "license": source["license"],
                "rights_verified": True,
                "rights_evidence": source["rights_evidence"],
                "privacy_review": True,
                "privacy_notes": source["privacy_notes"],
                "language": source.get("language", "unknown"),
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "content_sha256": page["content_sha256"],
                "content_type": page["content_type"],
                "bytes_read": page["bytes_read"],
                "text": page["text"],
                "training_eligible": False,
                "content_review": False,
                "review_status": "awaiting_content_review",
            }
            records.append(record)
        except (OSError, ValueError, urllib.error.URLError) as exc:
            fetch_errors.append({"source_id": source["source_id"], "reason": str(exc)})
    output_dir.mkdir(parents=True, exist_ok=True)
    records_path = output_dir / "research_records.jsonl"
    with records_path.open("w", encoding="utf-8", newline="\n") as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    report = {
        "status": "completed" if records else "no_pages_fetched",
        "source_count": len(sources),
        "fetched": len(records),
        "fetch_errors": fetch_errors,
        "records_path": str(records_path),
        "training_eligible": False,
        "notice": "Research extracts are untrusted reference material, not approved training data. Review content, rights and privacy separately before corpus intake.",
    }
    (output_dir / "research_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report
