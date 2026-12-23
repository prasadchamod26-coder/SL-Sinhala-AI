import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.web_research import research_sources, validate_source, _TextExtractor, _NoRedirectHandler


def source(url="https://example.org/sinhala"):
    return {
        "source_id": "example-1", "url": url, "title": "Example Sinhala source",
        "license": "CC-BY-4.0", "rights_verified": True,
        "rights_evidence": "https://example.org/license", "privacy_review": True,
        "privacy_notes": "Public educational text; no personal data identified.",
        "language": "si-LK", "human_reviewer": "reviewer@example.org",
        "rights_reviewed_at": "2026-12-24T10:00:00+05:30",
        "privacy_reviewed_at": "2026-12-24T10:00:00+05:30",
    }


class WebResearchTests(unittest.TestCase):
    def test_requires_explicit_https_allowlisted_host(self):
        validate_source(source(), ["example.org"])
        with self.assertRaisesRegex(ValueError, "allowlist"):
            validate_source(source("https://other.org/page"), ["example.org"])
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            validate_source(source("http://example.org/page"), ["example.org"])

    def test_redirect_handler_refuses_redirects_before_following(self):
        handler = _NoRedirectHandler()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://other.example/"))

    def test_blocks_unverified_rights_and_privacy(self):
        item = source()
        item["rights_verified"] = False
        with self.assertRaisesRegex(ValueError, "rights"):
            validate_source(item, ["example.org"])
        item = source()
        item["privacy_review"] = False
        with self.assertRaisesRegex(ValueError, "privacy"):
            validate_source(item, ["example.org"])

    def test_requires_auditable_rights_and_privacy_notes(self):
        item = source()
        del item["rights_evidence"]
        with self.assertRaisesRegex(ValueError, "rights_evidence"):
            validate_source(item, ["example.org"])
        item = source()
        item["privacy_notes"] = "   "
        with self.assertRaisesRegex(ValueError, "privacy_notes"):
            validate_source(item, ["example.org"])

    def test_requires_named_human_reviewer_and_timezone_aware_review_dates(self):
        item = source()
        del item["human_reviewer"]
        with self.assertRaisesRegex(ValueError, "human_reviewer"):
            validate_source(item, ["example.org"])
        item = source()
        item["rights_reviewed_at"] = "2026-12-24"
        with self.assertRaisesRegex(ValueError, "timezone"):
            validate_source(item, ["example.org"])
        item = source()
        item["privacy_reviewed_at"] = "not-a-date"
        with self.assertRaisesRegex(ValueError, "timezone"):
            validate_source(item, ["example.org"])
    def test_rejects_userinfo_and_nonstandard_ports(self):
        with self.assertRaises(ValueError):
            validate_source(source("https://user:pass@example.org/"), ["example.org"])
        with self.assertRaisesRegex(ValueError, "ports"):
            validate_source(source("https://example.org:8443/"), ["example.org"])

    def test_extractor_ignores_scripts_and_captures_title(self):
        parser = _TextExtractor()
        parser.feed("<html><title>සිංහල</title><script>secret()</script><p>හොඳ දවසක්</p></html>")
        self.assertEqual(" ".join(parser.title_parts), "සිංහල")
        self.assertIn("හොඳ දවසක්", " ".join(parser.parts))
        self.assertNotIn("secret", " ".join(parser.parts))

    def test_rejected_manifest_never_fetches(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "sources.jsonl"
            item = source()
            item["rights_verified"] = False
            manifest.write_text(json.dumps(item) + "\n", encoding="utf-8")
            with patch("app.web_research.fetch_public_page") as fetch:
                result = research_sources(manifest, root / "out", ["example.org"])
            self.assertEqual(result["status"], "rejected")
            fetch.assert_not_called()

    def test_research_records_are_not_automatically_training_eligible(self):
        # The fetch output must remain awaiting human content review.
        self.assertIn('"content_review": False', __import__("inspect").getsource(research_sources))

    def test_empty_manifest_is_blocked(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "sources.jsonl"
            manifest.write_text("", encoding="utf-8")
            result = research_sources(manifest, root / "out", ["example.org"])
            self.assertEqual(result["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
