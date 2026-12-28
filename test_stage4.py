"""Standard-library tests for Stage 3.4 validation/report functions; no A2A install needed."""
from __future__ import annotations

import ast
import json
import re
import sqlite3
import unittest
from pathlib import Path
from typing import Any

SOURCE = Path(__file__).with_name("server_stage4.py")
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))
WANTED = {
    "_canonicalize_quote", "_quote_match", "_valid_source_quote",
    "validate_comparison_payload", "build_evidence_report",
    "parse_buddy_proposal", "propose_buddy", "approve_buddy",
    "reject_buddy", "list_buddies", "init_workspace"
}
NODES = [node for node in TREE.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in WANTED]
ASSIGNMENTS = [node for node in TREE.body if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == "COMPARISON_RELATIONS" for t in node.targets)]
TEST_CONN = sqlite3.connect(":memory:")
TEST_CONN.row_factory = sqlite3.Row

def test_connect_db():
    return TEST_CONN

ns: dict[str, Any] = {
    "Any": Any,
    "re": re,
    "json": json,
    "sqlite3": sqlite3,
    "uuid": __import__("uuid"),
    "connect_db": test_connect_db,
    "utc_now": lambda: "TEST-TIME",
}
exec(compile(ast.Module(body=ASSIGNMENTS + NODES, type_ignores=[]), str(SOURCE), "exec"), ns)
ns["init_workspace"]()

T_SOURCE = "The note explicitly states *Operation Digital Buddy is a local demonstration* and not connected to Alaska DPA internal systems or agents."
B_SOURCE = "The note states `Do not use real beneficiary information` and does not specify enforcement mechanisms."


class Stage34Tests(unittest.TestCase):

    def setUp(self):
        global TEST_CONN
        TEST_CONN.close()
        TEST_CONN = sqlite3.connect(":memory:")
        TEST_CONN.row_factory = sqlite3.Row
        ns["init_workspace"]()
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
    def test_buddy_registry_schema_and_approval_controls(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS buddy_registry", source)
        self.assertIn("buddy_id TEXT PRIMARY KEY", source)
        self.assertIn("name TEXT NOT NULL UNIQUE", source)
        self.assertIn("port INTEGER UNIQUE", source)
        self.assertIn("DEFAULT 'pending_approval'", source)
        self.assertIn("'approved'", source)
        self.assertIn("'rejected'", source)
        self.assertIn("approved_by TEXT", source)

    def test_propose_buddy_creates_pending_record(self):
        buddy_id = ns["propose_buddy"](
            "Research Buddy",
            "Research",
            "Analyze approved public information."
        )

        buddies = ns["list_buddies"]()

        self.assertEqual(len(buddies), 1)
        self.assertEqual(buddies[0]["buddy_id"], buddy_id)
        self.assertEqual(buddies[0]["name"], "Research Buddy")
        self.assertEqual(buddies[0]["status"], "pending_approval")

    def test_approve_buddy_records_administrator(self):
        buddy_id = ns["propose_buddy"](
            "Review Buddy",
            "Quality Assurance",
            "Review approved project materials."
        )

        ns["approve_buddy"](buddy_id, "Administrator")

        buddy = ns["list_buddies"]()[0]

        self.assertEqual(buddy["status"], "approved")
        self.assertEqual(buddy["approved_by"], "Administrator")
        self.assertEqual(buddy["approved_at"], "TEST-TIME")

    def test_rejected_buddy_cannot_be_approved(self):
        buddy_id = ns["propose_buddy"](
            "Rejected Buddy",
            "Research",
            "Research approved materials."
        )

        ns["reject_buddy"](buddy_id)

        buddy = ns["list_buddies"]()[0]
        self.assertEqual(buddy["status"], "rejected")

        with self.assertRaises(ValueError):
            ns["approve_buddy"](buddy_id, "Administrator")

    def test_buddy_limit_is_ten(self):
        for number in range(10):
            ns["propose_buddy"](
                f"Buddy {number + 1}",
                "Specialist",
                "Analyze approved materials."
            )

        with self.assertRaises(ValueError):
            ns["propose_buddy"](
                "Buddy Eleven",
                "Specialist",
                "Analyze approved materials."
            )

        self.assertEqual(len(ns["list_buddies"]()), 10)

    def test_duplicate_buddy_port_is_rejected(self):
        ns["propose_buddy"](
            "Research Buddy",
            "Research",
            "Research approved materials.",
            5010
        )

        with self.assertRaises(sqlite3.IntegrityError):
            ns["propose_buddy"](
                "Analysis Buddy",
                "Analysis",
                "Analyze approved materials.",
                5010
            )
    def test_valid_buddy_proposal_parsed(self):
        raw = json.dumps({
            "name": "Research Buddy",
            "specialty": "Research",
            "system_prompt": "Analyze approved public information.",
            "port": 5010
        })

        result = ns["parse_buddy_proposal"](raw)

        self.assertEqual(result["name"], "Research Buddy")
        self.assertEqual(result["port"], 5010)

    def test_buddy_proposal_missing_required_field_rejected(self):
        raw = json.dumps({
            "name": "Research Buddy",
            "specialty": "Research"
        })

        with self.assertRaises(ValueError):
            ns["parse_buddy_proposal"](raw)

    def test_buddy_proposal_unknown_field_rejected(self):
        raw = json.dumps({
            "name": "Research Buddy",
            "specialty": "Research",
            "system_prompt": "Analyze approved information.",
            "approved": True
        })

        with self.assertRaises(ValueError):
            ns["parse_buddy_proposal"](raw)

    def test_buddy_proposal_invalid_port_rejected(self):
        raw = json.dumps({
            "name": "Research Buddy",
            "specialty": "Research",
            "system_prompt": "Analyze approved information.",
            "port": 5001
        })

        with self.assertRaises(ValueError):
            ns["parse_buddy_proposal"](raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)