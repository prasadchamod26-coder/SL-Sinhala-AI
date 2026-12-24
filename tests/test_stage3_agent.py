import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.stage3_agent import build_stage3_agent_packet, research_public_contacts


class Stage3AgentTests(unittest.TestCase):
    def test_contact_results_are_unverified_and_requests_are_unsent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "registry.jsonl"
            registry.write_text(json.dumps({
                "source_id": "source-1",
                "url": "https://example.org/sinhala",
                "title": "Sinhala dataset",
            }) + "\\n", encoding="utf-8")
            with patch("app.stage3_agent._fetch_contact_page",
                       return_value=("<html><a href='/contact'>Contact</a> info@example.org</html>", None)):
                report = build_stage3_agent_packet(registry, root / "out")
            source = report["sources"][0]
            self.assertEqual(source["possible_contact_count"], 1)
            self.assertEqual(source["drafts"][0]["status"], "draft_only_not_sent")
            self.assertFalse(source["drafts"][0]["send_authorized"])
            self.assertEqual(report["emails_sent"], 0)
            dossier = json.loads(Path(source["dossier"]).read_text(encoding="utf-8"))
            self.assertFalse(dossier["contact_verified_by_human"])

    def test_rejects_non_https_source(self):
        with self.assertRaises(ValueError):
            research_public_contacts({"url": "http://example.org/data"})

    def test_cross_host_redirect_is_blocked(self):
        with patch("app.stage3_agent.urlopen") as mocked:
            class Response:
                headers = {"Content-Type": "text/html"}
                def __enter__(self): return self
                def __exit__(self, *args): return False
                def geturl(self): return "https://evil.example/contact"
                def read(self, size): return b""
            mocked.return_value = Response()
            from app.stage3_agent import _fetch_contact_page
            body, error = _fetch_contact_page("https://example.org/contact", "example.org")
            self.assertIsNone(body)
            self.assertEqual(error, "cross_host_redirect_blocked")


if __name__ == "__main__":
    unittest.main()
