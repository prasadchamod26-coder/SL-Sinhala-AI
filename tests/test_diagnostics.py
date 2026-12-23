import unittest

from app.diagnostics import build_diagnostic_cases


class DiagnosticTests(unittest.TestCase):
    def test_syntax_error_becomes_evidence_backed_case(self):
        report = {"files": [{"path": "app/broken.py", "status": "syntax_error",
                             "error": {"message": "invalid syntax", "line": 7}}]}
        cases = build_diagnostic_cases(report)
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0]["rule_id"], "python_syntax_error")
        self.assertEqual(cases[0]["line"], 7)
        self.assertEqual(cases[0]["root_cause_status"], "unconfirmed_static_signal")
        self.assertTrue(cases[0]["human_review_required"])

    def test_flow_finding_is_correlated_with_function_context(self):
        report = {
            "files": [{"path": "app/handler.py", "status": "parsed", "findings": []}],
            "function_nodes": [{"id": "app.handler.handle", "name": "handle",
                                "module": "app.handler", "line": 1}],
            "function_call_edges": [],
            "flow_findings": [{"path": "app/handler.py", "function": "handle",
                               "line": 4, "sink": "eval", "severity": "high",
                               "confidence": "low", "message": "Possible input flow."}],
        }
        cases = build_diagnostic_cases(report)
        self.assertEqual(len(cases), 1)
        self.assertIn("app.handler.handle", cases[0]["related_context"]["functions"])
        self.assertIn("eval", cases[0]["evidence"])

    def test_heuristic_findings_are_prioritized_and_traceable(self):
        report = {"files": [
            {"path": "app/a.py", "status": "parsed", "findings": [
                {"rule_id": "broad_exception", "severity": "low", "confidence": "high",
                 "line": 9, "message": "Broad catch."}]},
            {"path": "app/b.py", "status": "parsed", "findings": [
                {"rule_id": "dynamic_code_execution", "severity": "high", "confidence": "high",
                 "line": 3, "message": "Dynamic execution."}]},
        ]}
        cases = build_diagnostic_cases(report)
        self.assertEqual(cases[0]["rule_id"], "dynamic_code_execution")
        self.assertEqual([case["priority"] for case in cases], [1, 2])
        self.assertEqual(cases[1]["line"], 9)

    def test_malformed_report_fails_closed(self):
        with self.assertRaises(ValueError):
            build_diagnostic_cases({"files": None})


if __name__ == "__main__":
    unittest.main()
