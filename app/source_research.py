"""Safe intake of fresh web-search results and permission-request drafts.

Search providers are injected by the runtime; this module never guesses contacts,
grants rights, sends messages, downloads corpora, or approves training.
"""
import json
import re
import os
from pathlib import Path
from urllib.parse import urlsplit, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

MAX_RESULTS = 200
SEARCH_TERMS = (
    "Sinhala language dataset corpus",
    "Sinhala speech dataset open data",
    "Sri Lanka Sinhala NLP research dataset",
    "Sinhala books digital library reuse permissions",
)


def _safe_https_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = urlsplit(value.strip())
        return (parsed.scheme == "https" and bool(parsed.hostname)
                and not parsed.username and not parsed.password
                and parsed.port in (None, 443))
    except ValueError:
        return False


def collect_search_results(search_provider, queries=None):
    """Call an injected search provider and normalise bounded, untrusted results."""
    if not callable(search_provider):
        raise ValueError("a configured search_provider callable is required")
    queries = tuple(queries or SEARCH_TERMS)
    if not queries or any(not isinstance(q, str) or not q.strip() for q in queries):
        raise ValueError("queries must contain non-empty strings")
    found = []
    for query in queries:
        batch = search_provider(query)
        if not isinstance(batch, list):
            raise ValueError("search provider must return a list for each query")
        for item in batch:
            if not isinstance(item, dict):
                continue
            url = item.get("url")
            if not _safe_https_url(url):
                continue
            found.append({
                "title": str(item.get("title", ""))[:300],
                "url": url.strip(),
                "snippet": str(item.get("snippet", ""))[:2000],
                "query": query,
                "evidence_status": "unverified_search_result",
                "source_owner": "",
                "contact_email": "",
                "contact_url": "",
                "contact_evidence_url": "",
                "contact_verified_by_human": False,
                "declared_license": "unknown",
                "rights_verified": False,
                "privacy_review": False,
                "training_eligible": False,
                "download_authorized": False,
                "permission_request_status": "not_drafted",
            })
            if len(found) >= MAX_RESULTS:
                break
        if len(found) >= MAX_RESULTS:
            break
    unique = {}
    for item in found:
        unique.setdefault(item["url"], item)
    return {
        "status": "completed",
        "queries": list(queries),
        "candidate_count": len(unique),
        "candidates": list(unique.values()),
        "search_provider_used": True,
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
        "notice": "Search results are untrusted leads. Verify source, owner, licence, provenance and privacy independently.",
    }


def draft_permission_request(candidate):
    """Create a reviewable email draft only from a human-verified public contact."""
    if not isinstance(candidate, dict):
        raise ValueError("candidate must be an object")
    email = candidate.get("contact_email", "")
    evidence = candidate.get("contact_evidence_url", "")
    if candidate.get("contact_verified_by_human") is not True:
        raise ValueError("public contact must be verified by a human first")
    if not isinstance(email, str) or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("a verified public contact email is required")
    if not _safe_https_url(evidence):
        raise ValueError("contact_evidence_url must be a verified HTTPS evidence URL")
    title = str(candidate.get("title") or "Sinhala language resource").strip()[:300]
    url = candidate.get("url", "")
    if not _safe_https_url(url):
        raise ValueError("candidate source URL must be HTTPS")
    subject = "Permission inquiry: " + title + " for Sinhala AI research"
    body = (
        "Hello,\n\n"
        "I am developing SL-Sinhala-AI, an independently owned Sinhala language AI project. "
        "I am writing to ask about the rights and conditions for using the resource below.\n\n"
        f"Resource: {title}\nSource: {url}\n\n"
        "Could you please clarify: (1) who owns the relevant dataset and underlying content; "
        "(2) the exact licence and whether commercial AI/LLM training is permitted; "
        "(3) required attribution, share-alike, redistribution or model-output conditions; "
        "(4) whether contributors/authors were informed and consented where personal data or "
        "voice recordings are involved; (5) retention, deletion and access restrictions; and "
        "(6) the process and any fees for obtaining written permission?\n\n"
        "No material will be downloaded into the training corpus or used for model training "
        "unless the applicable rights, privacy requirements and written permissions have been "
        "reviewed and approved. This inquiry does not accept any fee, contract or obligation.\n\n"
        "Thank you."
    )
    return {
        "status": "drafted",
        "to": email,
        "subject": subject,
        "body": body,
        "source_url": url,
        "contact_evidence_url": evidence,
        "send_authorized": False,
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
        "notice": "Draft only. Human review and explicit send approval are required; no email was sent.",
    }


def prepare_permission_drafts(payload):
    """Build drafts only for candidates with verified contact evidence."""
    candidates = payload.get("candidates") if isinstance(payload, dict) else None
    if not isinstance(candidates, list):
        raise ValueError("input must contain a candidates list")
    drafts, skipped = [], []
    for index, candidate in enumerate(candidates):
        try:
            drafts.append(draft_permission_request(candidate))
        except ValueError as exc:
            skipped.append({"index": index, "reason": str(exc)})
    return {
        "status": "completed",
        "draft_count": len(drafts),
        "skipped_count": len(skipped),
        "drafts": drafts,
        "skipped": skipped,
        "messages_sent": 0,
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
    }



def brave_search_provider(api_key=None, count=10, timeout=15):
    """Return a Brave Search API provider; API key is read from the environment."""
    key = api_key or os.environ.get("BRAVE_SEARCH_API_KEY", "")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("BRAVE_SEARCH_API_KEY is not configured")
    if not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= 20:
        raise ValueError("count must be an integer between 1 and 20")
    if not isinstance(timeout, (int, float)) or timeout <= 0 or timeout > 30:
        raise ValueError("timeout must be between 0 and 30 seconds")

    def search(query):
        if not isinstance(query, str) or not query.strip() or len(query) > 400:
            raise ValueError("query must be 1 to 400 characters")
        url = "https://api.search.brave.com/res/v1/web/search?" + urlencode({
            "q": query.strip(), "count": count, "search_lang": "en",
        })
        request = Request(url, headers={
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": key.strip(),
            "User-Agent": "SL-Sinhala-AI/0.1",
        })
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            # Never include request headers or credentials in error messages.
            if exc.code == 401 or exc.code == 403:
                raise RuntimeError("Brave Search authentication or plan access failed") from None
            if exc.code == 429:
                raise RuntimeError("Brave Search rate limit reached; retry later") from None
            raise RuntimeError(f"Brave Search HTTP error: {exc.code}") from None
        except URLError:
            raise RuntimeError("Brave Search network connection failed") from None
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise RuntimeError("Brave Search returned an invalid response") from None
        results = payload.get("web", {}).get("results", [])
        if not isinstance(results, list):
            raise RuntimeError("Brave Search response schema was unexpected")
        return [{
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "snippet": item.get("description", ""),
        } for item in results if isinstance(item, dict)]

    return search


def search_live_sinhala_sources(queries=None, api_key=None, count=10):
    """Perform live web search and return transient leads; never writes search data."""
    provider = brave_search_provider(api_key=api_key, count=count)
    result = collect_search_results(provider, queries or SEARCH_TERMS)
    result["provider"] = "Brave Search API"
    result["retention"] = "transient_only_no_file_written"
    result["notice"] = (
        "Live search completed. Results are unverified leads and are returned only in memory/stdout. "
        "Do not store or train on Brave Search API data unless Brave grants applicable retention rights."
    )
    return result


def read_search_results(path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("candidates"), list):
        raise ValueError("search result file must contain a candidates list")
    return payload
