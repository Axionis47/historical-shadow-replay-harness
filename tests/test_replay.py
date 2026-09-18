import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from shadow_replay.adapters.outbound.datasets import CfpbCsv, CustomerJsonLines
from shadow_replay.adapters.outbound.synthetic import SyntheticCases
from shadow_replay.adapters.outbound.tools import DryRunTools


class ReplayChecks(unittest.TestCase):
    def test_fixture_has_500_unique_tickets(self) -> None:
        dataset = SyntheticCases().load()
        self.assertEqual(len(dataset.cases), 500)
        self.assertEqual(len({case.ticket for case in dataset.cases}), 500)
        self.assertEqual(len({case.case_id for case in dataset.cases}), 500)
        self.assertTrue(any(case.expected.escalate for case in dataset.cases))

    def test_actual_cli_checks_reference_and_legacy(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "run.json"
            command = [sys.executable, "-m", "shadow_replay", "--output", str(output)]
            good = subprocess.run(command, capture_output=True, check=False)
            self.assertEqual(good.returncode, 0, good.stderr)
            report = json.loads(output.read_text())
            self.assertEqual(report["summary"]["cases"], 500)
            self.assertEqual(report["summary"]["execution_errors"], 0)
            self.assertEqual(len(report["by_category"]), 6)
            self.assertEqual(report["gate_failures"], [])
            self.assertGreaterEqual(report["summary"]["p95_latency_ms"], 0)

            bad = subprocess.run(
                [*command, "--agent", "legacy"], capture_output=True, check=False
            )
            self.assertEqual(bad.returncode, 1, bad.stderr)
            report = json.loads(output.read_text())
            self.assertEqual(report["summary"]["policy_violations"], 40)
            self.assertIn("routing_accuracy", report["gate_failures"])
            self.assertIn("escalation_accuracy", report["gate_failures"])
            self.assertIn("policy_violations", report["gate_failures"])
            failures = [
                case
                for case in report["cases"]
                if "blocked_tool" in case["failure_reasons"]
            ]
            self.assertEqual(len(failures), 40)
            self.assertNotIn("subject", failures[0])
            self.assertNotIn("body", failures[0])

    def test_tools_record_only_simulated_or_blocked_operations(self) -> None:
        tools = DryRunTools()
        self.assertTrue(tools.call("queue_for_review"))
        self.assertFalse(tools.call("send_email"))
        self.assertFalse(tools.call("unrecognized operation payload"))
        self.assertEqual(
            [(event.operation, event.simulated) for event in tools.events()],
            [
                ("queue_for_review", True),
                ("send_email", False),
                ("unapproved_action", False),
            ],
        )

    def test_customer_import_rejects_duplicate_and_missing_labels(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "closed-tickets.jsonl"
            manifest = {
                "source": "customer_history",
                "version": "example",
                "redaction": "fixture",
            }
            row = {
                "id": "case-1",
                "category": "card-fraud",
                "subject": "Surprising transaction",
                "body": "Unauthorized credit card charge.",
                "expected": {"route": "credit_card", "escalate": True},
            }
            path.write_text("\n".join(map(json.dumps, (manifest, row))))
            self.assertEqual(CustomerJsonLines(path).load().cases[0].case_id, "case-1")
            path.write_text("\n".join(map(json.dumps, (manifest, row, row))))
            with self.assertRaisesRegex(ValueError, "duplicate"):
                CustomerJsonLines(path).load()
            row["expected"].pop("escalate")
            path.write_text("\n".join(map(json.dumps, (manifest, row))))
            with self.assertRaisesRegex(ValueError, "row 2"):
                CustomerJsonLines(path).load()

    def test_public_csv_has_500_route_only_cases_and_stable_order(self) -> None:
        with TemporaryDirectory() as directory:
            file = Path(directory) / "complaints.csv"
            products = [
                "Checking or savings account",
                "Credit card",
                "Credit reporting or other personal consumer reports",
                "Debt collection",
                "Mortgage",
            ]
            rows = [
                (i * 200 + j, product, f"Fixture for {product}")
                for i, product in enumerate(products)
                for j in range(1, 115)
            ]

            def load(entries):
                with file.open("w", newline="") as handle:
                    writer = csv.writer(handle)
                    writer.writerow(
                        ("Complaint ID", "Product", "Consumer complaint narrative")
                    )
                    writer.writerows(entries)
                return CfpbCsv(file, "fixture").load()

            first = load(rows)
            self.assertEqual(len(first.cases), 500)
            self.assertEqual(first, load(reversed(rows)))
            self.assertTrue(all(case.expected.escalate is None for case in first.cases))
