"""Free, keyless discovery of public Sinhala data-source leads.

Search metadata is transient and untrusted. This module does not download datasets,
persist results, infer licences, contact owners, or approve training.
"""
import html
import json
import re
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

DEFAULT_QUERIES = (
    "Sinhala dataset corpus",
    "Sinhala NLP dataset",
    "Sinhala speech dataset",
)
MAX_RESULTS_PER_PROVIDER = 10
TIMEOUT_SECONDS = 12


def _request_json(url, headers=None):
    request_headers = {
        "Accept": "application/json",
        "User-Agent": "SL-Sinhala-AI/0.1 (public dataset discovery)",
    }
    if headers:
        request_headers.update(headers)
    request = Request(url, headers=request_headers)
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 403 or exc.code == 429:
            raise RuntimeError("rate_limited_or_access_denied") from None
        raise RuntimeError("http_error_" + str(exc.code)) from None
    except URLError:
        raise RuntimeError("network_unavailable") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("invalid_json_response") from None


def _github_search(query, limit):
    url = "https://api.github.com/search/repositories?" + urlencode({
        "q": query + " language:Python",
        "sort": "stars",
        "order": "desc",
        "per_page": limit,
    })
    payload = _request_json(url, {"Accept": "application/vnd.github+json"})
    items = payload.get("items", [])
    if not isinstance(items, list):
        raise RuntimeError("unexpected_github_response")
    return [{
        "title": item.get("full_name", ""),
        "url": item.get("html_url", ""),
        "snippet": (item.get("description") or "")[:1000],
        "provider": "GitHub",
        "resource_type": "repository_candidate",
    } for item in items if isinstance(item, dict)]


def _huggingface_search(query, limit):
    url = "https://huggingface.co/api/datasets?" + urlencode({
        "search": query,
        "limit": limit,
        "sort": "downloads",
        "direction": "-1",
    })
    payload = _request_json(url)
    if not isinstance(payload, list):
        raise RuntimeError("unexpected_huggingface_response")
    rows = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        dataset_id = item.get("id")
        if not isinstance(dataset_id, str) or not dataset_id.strip():
            continue
        card = item.get("cardData") or {}
        description = card.get("description", "") if isinstance(card, dict) else ""
        tags = item.get("tags", [])
        tag_text = ", ".join(str(tag) for tag in tags[:12]) if isinstance(tags, list) else ""
        rows.append({
            "title": dataset_id,
            "url": "https://huggingface.co/datasets/" + quote(dataset_id, safe="/"),
            "snippet": (str(description) + (" Tags: " + tag_text if tag_text else ""))[:1500],
            "provider": "Hugging Face",
            "resource_type": "dataset_candidate",
        })
    return rows


def _wikimedia_search(query, limit):
    url = "https://si.wikipedia.org/w/api.php?" + urlencode({
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srnamespace": 0,
        "srlimit": limit,
        "format": "json",
        "utf8": 1,
    })
    payload = _request_json(url)
    rows = payload.get("query", {}).get("search", [])
    if not isinstance(rows, list):
        raise RuntimeError("unexpected_wikimedia_response")
    output = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        title = item.get("title", "")
        if not isinstance(title, str) or not title:
            continue
        snippet = re.sub(r"<[^>]*>", " ", str(item.get("snippet", "")))
        output.append({
            "title": title,
            "url": "https://si.wikipedia.org/wiki/" + quote(title.replace(" ", "_"), safe="()_"),
            "snippet": html.unescape(snippet)[:1200],
            "provider": "Sinhala Wikipedia",
            "resource_type": "encyclopedia_page_candidate",
        })
    return output


PROVIDERS = (
    ("GitHub", _github_search),
    ("Hugging Face", _huggingface_search),
    ("Sinhala Wikipedia", _wikimedia_search),
)


def search_public_sinhala_sources(queries=None, limit=5):
    """Search free public endpoints; returns transient leads and per-provider errors."""
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_RESULTS_PER_PROVIDER:
        raise ValueError("limit must be an integer between 1 and 10")
    selected = tuple(queries or DEFAULT_QUERIES)
    if not selected or len(selected) > 5 or any(
        not isinstance(query, str) or not query.strip() or len(query) > 200
        for query in selected
    ):
        raise ValueError("provide 1 to 5 non-empty queries of at most 200 characters")

    results = []
    errors = []
    for query in selected:
        for provider_name, search in PROVIDERS:
            try:
                batch = search(query, limit)
                for item in batch:
                    url = item.get("url", "")
                    if not isinstance(url, str) or not url.startswith("https://"):
                        continue
                    results.append({
                        "title": str(item.get("title", ""))[:300],
                        "url": url,
                        "snippet": str(item.get("snippet", ""))[:1500],
                        "provider": provider_name,
                        "resource_type": item.get("resource_type", "unknown"),
                        "query": query,
                        "licence": "not_checked",
                        "owner_verified": False,
                        "rights_verified": False,
                        "privacy_review": False,
                        "training_eligible": False,
                        "download_authorized": False,
                    })
            except (RuntimeError, ValueError) as exc:
                errors.append({"provider": provider_name, "query": query, "error": str(exc)})

    unique = {}
    for item in results:
        unique.setdefault(item["url"], item)
    candidates = list(unique.values())
    return {
        "status": "completed" if candidates or not errors else "unavailable",
        "providers": [name for name, _ in PROVIDERS],
        "queries": list(selected),
        "candidate_count": len(candidates),
        "candidates": candidates,
        "provider_errors": errors,
        "retention": "transient_only_not_saved",
        "external_contacts_sent": 0,
        "datasets_downloaded": 0,
        "rights_verified": False,
        "privacy_review": False,
        "training_eligible": False,
        "notice": (
            "These are unverified discovery leads only. Search metadata is printed for this run "
            "and is not saved. Check each dataset's exact licence, provenance, privacy and "
            "commercial AI-training permissions before any download or training."
        ),
    }
