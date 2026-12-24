"""Least-privilege Gmail bridge for Stage 3.
Scheduled runs can create drafts and monitor replies. Sending is never automated:
one message requires a content-bound approval and a live interactive confirmation.
"""
import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

API = "https://gmail.googleapis.com/gmail/v1/users/me"
TOKEN_URL = "https://oauth2.googleapis.com/token"
TIMEOUT = 20
PROCESSED_LABEL = "SL_Sinhala_AI_Processed"
REVIEW_LABEL = "SL_Sinhala_AI_Review"
POSITIVE = (
    r"\bwe (?:hereby )?(?:grant|give) permission\b",
    r"\bpermission is granted\b",
    r"\bexplicitly permit\b",
    r"\bauthori[sz]e (?:you|sl[- ]sinhala[- ]ai)\b",
)
NEGATIVE = (
    r"\bdo not permit\b", r"\bnot authorised\b", r"\bnot authorized\b",
    r"\bpermission denied\b", r"\bno permission\b",
)
COMMERCIAL = r"\bcommercial\b"
AI_TRAINING = r"\b(?:ai|artificial intelligence) training\b"
RESOURCE = r"\b(?:dataset|corpus|resource|materials?)\b"


def _json_request(url, method="GET", payload=None, token=None, form=False):
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        if form:
            data = urlencode(payload).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    request = Request(url, data=data, headers=headers, method=method)
    try:
        with urlopen(request, timeout=TIMEOUT) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Gmail API response exceeded safety limit")
            return json.loads(raw.decode("utf-8")) if raw else {}
    except HTTPError as exc:
        detail = exc.read(4096).decode("utf-8", "replace")
        raise RuntimeError("Gmail API HTTP %s: %s" % (exc.code, detail)) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError("Gmail API network failure") from exc


def access_token(env=None):
    env = env or os.environ
    required = ("GMAIL_CLIENT_ID", "GMAIL_CLIENT_SECRET", "GMAIL_REFRESH_TOKEN")
    missing = [key for key in required if not env.get(key)]
    if missing:
        raise RuntimeError("missing Gmail OAuth secrets: " + ", ".join(missing))
    result = _json_request(TOKEN_URL, method="POST", form=True, payload={
        "client_id": env["GMAIL_CLIENT_ID"],
        "client_secret": env["GMAIL_CLIENT_SECRET"],
        "refresh_token": env["GMAIL_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    })
    token = result.get("access_token")
    if not isinstance(token, str) or not token:
        raise RuntimeError("Google did not return an access token")
    return token


def _api(token, path, method="GET", payload=None):
    return _json_request(API + path, method=method, payload=payload, token=token)


def _headers(message):
    return {item.get("name", "").lower(): item.get("value", "")
            for item in message.get("payload", {}).get("headers", [])}


def sent_thread_mapping(message):
    """Extract a durable source/thread mapping from a sent message's custom header."""
    headers = _headers(message)
    source_id = headers.get("x-sl-sinhala-source-id", "").strip()
    recipient = parseaddr(headers.get("to", ""))[1].lower()
    thread_id = message.get("threadId", "")
    if not source_id or not recipient or not thread_id:
        return None
    return thread_id, {"source_id": source_id, "to": recipient}


def _has_attachment(payload):
    if not isinstance(payload, dict):
        return False
    if payload.get("filename"):
        return True
    return any(_has_attachment(part) for part in payload.get("parts", []))


def _decode_body(payload):
    chunks = []

    def walk(part):
        data = part.get("body", {}).get("data")
        if data:
            try:
                decoded = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
                chunks.append(decoded.decode("utf-8", "replace"))
            except (ValueError, TypeError):
                pass
        for child in part.get("parts", []):
            walk(child)

    walk(payload or {})
    return "\n".join(chunks)


def classify_permission_reply(body):
    """Detect a candidate signal only; never decide that legal permission exists."""
    text = re.sub(r"\s+", " ", (body or "").lower())
    negative = any(re.search(pattern, text) for pattern in NEGATIVE)
    positive = any(re.search(pattern, text) for pattern in POSITIVE)
    scope = bool(re.search(COMMERCIAL, text) and re.search(AI_TRAINING, text)
                 and re.search(RESOURCE, text))
    return {
        "candidate_signal": "negative_or_restricted" if negative else (
            "explicit_scope_candidate" if positive and scope else "ambiguous_or_incomplete"
        ),
        "explicit_permission_language_detected": positive and not negative,
        "commercial_ai_training_scope_detected": scope,
        "human_evidence_review_required": True,
        "permission_granted": False,
    }


def validate_send_approval(payload):
    """Bind approval to one exact email; live owner confirmation is still mandatory."""
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        return False
    required = ("source_id", "to", "subject", "body", "approved_by",
                "approved_at", "message_sha256")
    if any(not isinstance(payload.get(key), str) or not payload[key].strip()
           for key in required):
        return False
    if payload.get("decision") != "approve_send_one_message":
        return False
    canonical = "\n".join((payload["source_id"], payload["to"].strip().lower(), payload["subject"], payload["body"]))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if digest != payload["message_sha256"]:
        return False
    try:
        stamp = datetime.fromisoformat(payload["approved_at"].replace("Z", "+00:00"))
        return stamp.tzinfo is not None and stamp.utcoffset() is not None
    except ValueError:
        return False


def create_verified_contact_drafts(registry_path="data/research/source-registry.jsonl",
                                   report_path="reports/gmail-drafts-latest.json"):
    """Create Gmail drafts only for explicitly human-verified contacts; never send."""
    token = access_token()
    registry = Path(registry_path)
    if registry.is_symlink() or not registry.is_file():
        raise ValueError("source registry must be a regular file")
    created = []
    for line in registry.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        email = row.get("contact_email", "")
        if row.get("contact_verified_by_human") is not True or not re.fullmatch(
                r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            continue
        msg = EmailMessage()
        source_id = row.get("source_id") or row.get("url")
        if not isinstance(source_id, str) or "\r" in source_id or "\n" in source_id:
            continue
        msg["To"] = email
        msg["Subject"] = "Permission inquiry: %s for SL-Sinhala-AI" % (
            row.get("title") or "Sinhala resource")
        msg["X-SL-Sinhala-Source-ID"] = source_id
        msg.set_content(
            "Hello,\n\nI am developing SL-Sinhala-AI, an independent Sinhala-language AI project. "
            "Please confirm whether you own or control the rights to this exact resource and whether "
            "commercial AI training is permitted. Please specify the applicable licence, scope, "
            "attribution, privacy, consent, retention, deletion and redistribution conditions.\n\n"
            "No material will be downloaded or used for training unless rights and privacy requirements "
            "are confirmed in writing. This inquiry accepts no fee or contract.\n\nThank you."
        )
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii").rstrip("=")
        draft = _api(token, "/drafts", "POST", {"message": {"raw": raw}})
        created.append({
            "source_id": source_id,
            "draft_id": draft.get("id"),
            "thread_id": draft.get("message", {}).get("threadId"),
            "to": email,
            "status": "draft_created_not_sent",
        })
    result = {"status": "completed", "drafts_created": len(created),
              "emails_sent": 0, "drafts": created,
              "notice": "Drafts only. No email was sent."}
    _write_report(report_path, result)
    return result


def _write_report(path, payload):
    target = Path(path)
    if target.is_symlink():
        raise ValueError("refusing symlink report")
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    if temporary.is_symlink():
        raise ValueError("refusing symlink temporary report")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    temporary.replace(target)


def poll_approval_inbox(map_path="data/approvals/outbound-message-map.jsonl",
                        report_path="reports/gmail-inbox-latest.json"):
    """Poll Gmail replies matched to known sent threads; retain only evidence metadata."""
    token = access_token()
    label_result = _api(token, "/labels")
    labels = {x.get("name"): x.get("id") for x in label_result.get("labels", [])}
    label_id = labels.get(PROCESSED_LABEL)
    if not label_id:
        created = _api(token, "/labels", "POST", {
            "name": PROCESSED_LABEL,
            "labelListVisibility": "labelShow",
            "messageListVisibility": "show",
        })
        label_id = created["id"]
    review_label_id = labels.get(REVIEW_LABEL)
    if not review_label_id:
        created = _api(token, "/labels", "POST", {
            "name": REVIEW_LABEL,
            "labelListVisibility": "labelShow",
            "messageListVisibility": "show",
        })
        review_label_id = created["id"]
    thread_map = {}
    # Gmail itself is the durable store: rebuild sent-thread mappings each run.
    sent_query = quote('in:sent newer_than:180d "SL-Sinhala-AI"', safe="")
    sent_listing = _api(token, "/messages?q=" + sent_query)
    for sent_item in sent_listing.get("messages", [])[:100]:
        sent_message = _api(token, "/messages/" + sent_item["id"] + "?format=full")
        mapping = sent_thread_mapping(sent_message)
        if mapping:
            thread_map[mapping[0]] = mapping[1]
    map_file = Path(map_path)
    if map_file.exists():
        if map_file.is_symlink():
            raise ValueError("refusing symlink outbound map")
        for line in map_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                if item.get("thread_id") and item.get("source_id"):
                    thread_map[item["thread_id"]] = item
    query = "in:anywhere newer_than:180d -label:" + PROCESSED_LABEL + " {permission SL-Sinhala-AI}"
    listing = _api(token, "/messages?q=" + quote(query, safe=""))
    results = []
    for item in listing.get("messages", [])[:100]:
        message = _api(token, "/messages/" + item["id"] + "?format=full")
        headers = _headers(message)
        thread = message.get("threadId", "")
        mapping = thread_map.get(thread)
        body = _decode_body(message.get("payload", {}))
        sender_header = headers.get("from", "")
        sender = parseaddr(sender_header)[1].lower()
        expected_sender = mapping.get("to", "").lower() if mapping else ""
        sender_match = bool(mapping and expected_sender and sender == expected_sender)
        classification = classify_permission_reply(body)
        results.append({
            "message_id": message.get("id"),
            "thread_id": thread,
            "source_id": mapping.get("source_id") if mapping else None,
            "from": headers.get("from", ""),
            "subject": headers.get("subject", ""),
            "internal_date": message.get("internalDate"),
            "matched_known_request_thread": bool(mapping),
            "sender_matches_requested_contact": sender_match,
            "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            **classification,
            "status": "pending_human_evidence_review" if sender_match
                      else "unmatched_or_unverified_sender",
            "attachments_present": _has_attachment(message.get("payload", {})),
        })
        labels_to_add = [label_id]
        if sender_match:
            labels_to_add.append(review_label_id)
        _api(token, "/messages/" + item["id"] + "/modify", "POST",
             {"addLabelIds": labels_to_add})
    result = {
        "status": "completed",
        "messages_checked": len(results),
        "candidate_replies": results,
        "permission_approvals_granted": 0,
        "notice": "Email headers and wording are signals only. Open the original Gmail thread and verify authority, exact resource, licence, privacy basis and attachments with a human reviewer.",
    }
    _write_report(report_path, result)
    return result


def send_one_approved_message(approval_path):
    """Send exactly one message after a content-bound approval and live confirmation."""
    target = Path(approval_path)
    if target.is_symlink() or not target.is_file():
        raise ValueError("approval file must be a regular file")
    approval = json.loads(target.read_text(encoding="utf-8"))
    if not validate_send_approval(approval):
        raise ValueError("message approval is invalid or does not match the exact email content")
    registry_path = Path("data/research/source-registry.jsonl")
    if registry_path.is_symlink() or not registry_path.is_file():
        raise ValueError("source registry missing; cannot verify approved recipient")
    matching = []
    for line in registry_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if (row.get("source_id") or row.get("url")) == approval["source_id"]:
                matching.append(row)
    if len(matching) != 1 or matching[0].get("contact_verified_by_human") is not True:
        raise ValueError("source contact is not uniquely verified by a human")
    if matching[0].get("contact_email", "").lower() != approval["to"].lower():
        raise ValueError("approved recipient does not match the human-verified source contact")
    if not sys.stdin.isatty():
        raise RuntimeError("sending requires an interactive terminal and live owner confirmation")
    expected = "SEND " + approval["message_sha256"][:12]
    print("Recipient:", approval["to"])
    print("Subject:", approval["subject"])
    print("Message:", approval["body"])
    if input("To send this exact message, type %s: " % expected).strip() != expected:
        raise RuntimeError("send cancelled; no message sent")
    token = access_token()
    msg = EmailMessage()
    msg["To"] = approval["to"]
    msg["Subject"] = approval["subject"]
    if "\r" in approval["source_id"] or "\n" in approval["source_id"]:
        raise ValueError("source_id contains invalid header characters")
    msg["X-SL-Sinhala-Source-ID"] = approval["source_id"]
    msg.set_content(approval["body"])
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii").rstrip("=")
    sent = _api(token, "/messages/send", "POST", {"raw": raw})
    thread_id = sent.get("threadId")
    if thread_id:
        map_path = Path("data/approvals/outbound-message-map.jsonl")
        if map_path.is_symlink():
            raise ValueError("refusing symlink outbound message map")
        map_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "thread_id": thread_id, "source_id": approval["source_id"],
            "to": approval["to"], "subject": approval["subject"],
            "message_id": sent.get("id"),
            "sent_at": datetime.now(timezone.utc).isoformat(),
        }
        with map_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return {"status": "sent", "message_id": sent.get("id"),
            "thread_id": thread_id, "recipient": approval["to"]}


def main():
    import argparse
    parser = argparse.ArgumentParser(description="SL-Sinhala-AI Gmail bridge")
    sub = parser.add_subparsers(dest="command", required=True)
    drafts = sub.add_parser("create-drafts")
    drafts.add_argument("--registry", default="data/research/source-registry.jsonl")
    drafts.add_argument("--report", default="reports/gmail-drafts-latest.json")
    poll = sub.add_parser("poll")
    poll.add_argument("--map", default="data/approvals/outbound-message-map.jsonl")
    poll.add_argument("--report", default="reports/gmail-inbox-latest.json")
    send = sub.add_parser("send-approved")
    send.add_argument("approval_file")
    args = parser.parse_args()
    if args.command == "create-drafts":
        result = create_verified_contact_drafts(args.registry, args.report)
    elif args.command == "poll":
        result = poll_approval_inbox(args.map, args.report)
    else:
        result = send_one_approved_message(args.approval_file)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
