import unittest

from app.source_research import (
    collect_search_results, draft_permission_request, prepare_permission_drafts,\n    brave_search_provider, search_live_sinhala_sources,
)


class SourceResearchTests(unittest.TestCase):
    def test_search_results_are_normalised_and_untrusted(self):
        def provider(query):
            return [
                {"title": "Sinhala data", "url": "https://example.org/data", "snippet": "lead"},
                {"title": "bad", "url": "http://example.org"},
                {"title": "credential", "url": "https://user:pass@example.org"},
            ]
        result = collect_search_results(provider, ["Sinhala corpus"])
        self.assertEqual(result["candidate_count"], 1)
        row = result["candidates"][0]
        self.assertFalse(row["rights_verified"])
        self.assertFalse(row["privacy_review"])
        self.assertFalse(row["training_eligible"])
        self.assertEqual(row["contact_email"], "")

    def test_deduplicates_urls_and_caps_results(self):
        result = collect_search_results(lambda q: [
            {"url": "https://example.org/a"}, {"url": "https://example.org/a"}
        ], ["one", "two"])
        self.assertEqual(result["candidate_count"], 1)

    def test_provider_must_be_configured(self):
        with self.assertRaises(ValueError):
            collect_search_results(None, ["Sinhala"])

    def test_permission_draft_requires_human_verified_contact(self):
        candidate = {
            "title": "Sinhala corpus", "url": "https://example.org/data",
            "contact_email": "owner@example.org",
            "contact_evidence_url": "https://example.org/contact",
            "contact_verified_by_human": False,
        }
        with self.assertRaises(ValueError):
            draft_permission_request(candidate)

    def test_verified_contact_creates_draft_not_send(self):
        candidate = {
            "title": "Sinhala corpus", "url": "https://example.org/data",
            "contact_email": "owner@example.org",
            "contact_evidence_url": "https://example.org/contact",
            "contact_verified_by_human": True,
        }
        result = draft_permission_request(candidate)
        self.assertEqual(result["status"], "drafted")
        self.assertFalse(result["send_authorized"])
        self.assertFalse(result["training_eligible"])
        self.assertIn("commercial AI/LLM training", result["body"])

    def test_batch_skips_unverified_contacts(self):
        result = prepare_permission_drafts({"candidates": [
            {"title": "No contact", "url": "https://example.org"}
        ]})
        self.assertEqual(result["draft_count"], 0)
        self.assertEqual(result["skipped_count"], 1)
        self.assertEqual(result["messages_sent"], 0)


if __name__ == "__main__":
    unittest.main()
