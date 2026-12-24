import unittest
from unittest.mock import patch

from app.public_search import (
    search_public_sinhala_sources,
    _github_search,
    _huggingface_search,
    _wikimedia_search,
)


class PublicSearchTests(unittest.TestCase):
    def test_github_maps_repository_candidates(self):
        payload = {"items": [{
            "full_name": "example/sinhala-data",
            "html_url": "https://github.com/example/sinhala-data",
            "description": "Sinhala dataset",
        }]}
        with patch("app.public_search._request_json", return_value=payload):
            rows = _github_search("Sinhala dataset", 3)
        self.assertEqual(rows[0]["provider"], "GitHub")
        self.assertEqual(rows[0]["resource_type"], "repository_candidate")

    def test_huggingface_maps_dataset_candidates(self):
        with patch("app.public_search._request_json", return_value=[{
            "id": "owner/sinhala-corpus",
            "cardData": {"description": "Sinhala text"},
            "tags": ["language:si"],
        }]):
            rows = _huggingface_search("Sinhala", 3)
        self.assertEqual(rows[0]["url"], "https://huggingface.co/datasets/owner/sinhala-corpus")
        self.assertIn("language:si", rows[0]["snippet"])

    def test_wikimedia_maps_sinhala_pages_and_strips_markup(self):
        with patch("app.public_search._request_json", return_value={
            "query": {"search": [{"title": "සිංහල", "snippet": "<span>භාෂාව</span>"}]}
        }):
            rows = _wikimedia_search("සිංහල", 3)
        self.assertIn("/wiki/", rows[0]["url"])
        self.assertNotIn("<span>", rows[0]["snippet"])

    def test_partial_provider_failure_does_not_hide_other_results(self):
        def github(query, limit):
            return [{"title": "Repo", "url": "https://github.com/a/b",
                     "snippet": "", "provider": "GitHub",
                     "resource_type": "repository_candidate"}]
        def unavailable(query, limit):
            raise RuntimeError("network_unavailable")
        providers = (("GitHub", github), ("Hugging Face", unavailable),
                     ("Sinhala Wikipedia", unavailable))
        with patch("app.public_search.PROVIDERS", providers):
            result = search_public_sinhala_sources(["Sinhala dataset"], 2)
        self.assertEqual(result["candidate_count"], 1)
        self.assertGreater(result["provider_errors"].__len__(), 0)

    def test_results_never_gain_approval_or_persist(self):
        fake_rows = [{
            "title": "Lead", "url": "https://github.com/a/b", "snippet": "",
            "provider": "GitHub", "resource_type": "repository_candidate",
        }]
        with patch("app.public_search.PROVIDERS", (("GitHub", lambda q, n: fake_rows),)):
            result = search_public_sinhala_sources(["Sinhala"], 1)
        self.assertEqual(result["retention"], "transient_only_not_saved")
        self.assertFalse(result["candidates"][0]["rights_verified"])
        self.assertFalse(result["candidates"][0]["privacy_review"])
        self.assertFalse(result["candidates"][0]["training_eligible"])
        self.assertEqual(result["datasets_downloaded"], 0)

    def test_query_and_limit_bounds(self):
        with self.assertRaises(ValueError):
            search_public_sinhala_sources([""], 1)
        with self.assertRaises(ValueError):
            search_public_sinhala_sources(["Sinhala"], 11)


if __name__ == "__main__":
    unittest.main()
