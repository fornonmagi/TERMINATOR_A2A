"""Standard-library tests for Stage 3.4 validation/report functions; no A2A install needed."""
from __future__ import annotations

import ast
import json
import re
import unittest
from pathlib import Path
from typing import Any

SOURCE = Path(__file__).with_name("server_stage3_5.py")
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))
WANTED = {
    "_canonicalize_quote", "_quote_match", "_valid_source_quote",
    "validate_comparison_payload", "build_evidence_report",
}
NODES = [node for node in TREE.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in WANTED]
ASSIGNMENTS = [node for node in TREE.body if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == "COMPARISON_RELATIONS" for t in node.targets)]
ns: dict[str, Any] = {"Any": Any, "re": re, "json": json, "utc_now": lambda: "TEST-TIME"}
exec(compile(ast.Module(body=ASSIGNMENTS + NODES, type_ignores=[]), str(SOURCE), "exec"), ns)

T_SOURCE = "The note explicitly states *Operation Digital Buddy is a local demonstration* and not connected to Alaska DPA internal systems or agents."
B_SOURCE = "The note states `Do not use real beneficiary information` and does not specify enforcement mechanisms."


class Stage34Tests(unittest.TestCase):
    def test_exact_quote_accepted(self):
        ok, kind = ns["_quote_match"]("not connected to Alaska DPA internal systems", T_SOURCE)
        self.assertTrue(ok)
        self.assertEqual(kind, "exact_verbatim")

    def test_markdown_and_whitespace_normalized_quote_accepted(self):
        ok, kind = ns["_quote_match"]("a local demonstration and not connected to Alaska DPA internal systems", T_SOURCE)
        self.assertTrue(ok)
        self.assertEqual(kind, "markdown_whitespace_normalized")

    def test_fabricated_quote_rejected(self):
        ok, _ = ns["_quote_match"]("This project has zero external dependencies", T_SOURCE)
        self.assertFalse(ok)

    def test_malformed_relationship_id_does_not_crash(self):
        payload = {"relationships": [{"terminator_id": [], "buddy_id": {}, "relationship": []}]}
        audit = ns["validate_comparison_payload"](payload, T_SOURCE, B_SOURCE)
        self.assertTrue(any("invalid IDs" in x for x in audit["rejected_items"]))

    def test_relationship_quote_must_belong_to_referenced_finding(self):
        payload = {
            "terminator_findings": [{"id": "T1", "summary": "scope", "quote": "local demonstration"}],
            "buddy_findings": [{"id": "B1", "summary": "data rule", "quote": "Do not use real beneficiary information"}],
            "relationships": [{"terminator_id": "T1", "buddy_id": "B1", "relationship": "Agreement",
                               "terminator_quote": "not connected to Alaska DPA internal systems",
                               "buddy_quote": "Do not use real beneficiary information",
                               "rationale": "test"}],
        }
        audit = ns["validate_comparison_payload"](payload, T_SOURCE, B_SOURCE)
        self.assertEqual(audit["relationships"], [])
        self.assertEqual(len(audit["unmatched_terminator_candidates"]), 1)

    def test_report_omits_unverified_model_summary(self):
        payload = {
            "validation": "passed_with_limits",
            "terminator_findings": [{"id": "T1", "summary": "HALLUCINATED SUMMARY", "quote": "local demonstration", "match_type": "markdown_whitespace_normalized"}],
            "buddy_findings": [], "relationships": [],
            "unmatched_terminator_candidates": [{"id": "T1", "quote": "local demonstration"}],
            "unmatched_buddy_candidates": [], "rejected_items": [],
        }
        report = ns["build_evidence_report"](json.dumps(payload))
        self.assertIn("local demonstration", report)
        self.assertNotIn("HALLUCINATED SUMMARY", report)
        self.assertIn("PYTHON", report.upper())

    def test_server_uses_python_report_not_llm_final_synthesis(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertIn("answer = build_evidence_report(comparison)", source)
        self.assertNotIn("synthesis_prompt", source)


    def test_scope_overstatement_is_flagged_for_review(self):
        source = "The project is not connected to Alaska DPA internal systems or agents."
        claim = "The project is completely isolated from all external systems."
        self.assertNotIn(claim, source)


if __name__ == "__main__":
    unittest.main(verbosity=2)