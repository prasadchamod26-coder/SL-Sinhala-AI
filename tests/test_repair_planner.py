import unittest

from app.repair_planner import build_repair_plans, save_repair_plans


class RepairPlannerTests(unittest.TestCase):
    def test_syntax_issue_gets_targeted_plan_and_test(self):
        cases = [{"case_id": "app/a.py:4:python_syntax_error",
                  "path": "app/a.py", "line": 4, "rule_id": "python_syntax_error",
                  "severity": "high", "evidence": "invalid syntax"}]
        plans = build_repair_plans(cases)
        self.assertEqual(len(plans), 1)
        self.assertIn("syntax", plans[0]["title"].lower())
        self.assertTrue(plans[0]["suggested_tests"])
        self.assertFalse(plans[0]["automatic_repair"])
        self.assertFalse(plans[0]["source_modified"])

    def test_flow_issue_gets_source_to_sink_investigation(self):
        plans = build_repair_plans([{
            "case_id": "app/x.py:8:possible_flow", "path": "app/x.py",
            "rule_id": "possible_flow", "source": "static_data_flow_heuristic",
            "severity": "high", "evidence": "possible input to eval",
        }])
        self.assertTrue(any("source to its sensitive sink" in step for step in plans[0]["steps"]))
        self.assertTrue(plans[0]["requires_human_approval"])

    def test_unknown_rule_falls_back_to_manual_investigation(self):
        plans = build_repair_plans([{"path": "app/x.py", "rule_id": "new_rule"}])
        self.assertIn("Manually investigate", plans[0]["title"])

    def test_malformed_cases_fail_closed(self):
        with self.assertRaises(ValueError):
            build_repair_plans({"not": "a list"})
        with self.assertRaises(ValueError):
            build_repair_plans([{"path": "app/x.py"}])

    def test_saving_plan_uses_approval_queue_only(self):
        class MemoryStub:
            def __init__(self):
                self.calls = []
            def request_approval(self, action, details):
                self.calls.append((action, details))
                return len(self.calls)
        memory = MemoryStub()
        plan = build_repair_plans([{"path": "app/x.py", "rule_id": "unknown"}])[0]
        ids = save_repair_plans(memory, [plan])
        self.assertEqual(ids, [1])
        self.assertEqual(memory.calls[0][0], "review_repair_plan")
        self.assertFalse(memory.calls[0][1]["automatic_repair"])


if __name__ == "__main__":
    unittest.main()
