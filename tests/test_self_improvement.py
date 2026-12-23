import tempfile
import unittest
from pathlib import Path

from app.memory import Memory
from app.self_improvement import build_improvement_proposals, save_improvement_proposals


class SelfImprovementProposalTests(unittest.TestCase):
    def test_syntax_error_becomes_human_review_proposal(self):
        report = {
            "files": [{
                "path": "app/broken.py",
                "status": "syntax_error",
                "error": {"message": "invalid syntax", "line": 4},
            }]
        }
        proposals = build_improvement_proposals(report)
        self.assertEqual(len(proposals), 1)
        self.assertEqual(proposals[0]["target"], "app/broken.py")
        self.assertTrue(proposals[0]["requires_human_approval"])

    def test_proposal_is_saved_to_existing_approval_queue(self):
        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "core.db")
            proposals = [{
                "title": "Review syntax issue",
                "target": "app/example.py",
                "reason": "Parser found an error.",
                "suggested_action": "Manual review.",
                "risk": "medium",
                "requires_human_approval": True,
            }]
            ids = save_improvement_proposals(memory, proposals)
            pending = memory.pending_approvals()
            self.assertEqual(ids, [pending[0]["id"]])
            self.assertEqual(pending[0]["action"], "review_code_improvement")

    def test_rejects_path_traversal_and_non_approved_target(self):
        bad = [{
            "title": "Unsafe",
            "target": "../../outside.py",
            "requires_human_approval": True,
        }]
        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "core.db")
            with self.assertRaises(ValueError):
                save_improvement_proposals(memory, bad)

    def test_rejects_proposal_without_human_approval(self):
        bad = [{
            "title": "Unsafe automatic change",
            "target": "app/example.py",
            "requires_human_approval": False,
        }]
        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "core.db")
            with self.assertRaises(ValueError):
                save_improvement_proposals(memory, bad)


if __name__ == "__main__":
    unittest.main()
