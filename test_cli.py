"""Run the public command in a fresh process, including argument and JSON handling."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).with_name("checker.py")


def run_cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True,
                          text=True, timeout=5)


class CliTests(unittest.TestCase):
    def invoke(self, policy, answer):
        process = run_cli(policy, answer)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stderr, "")
        return json.loads(process.stdout)

    def test_demo(self):
        result = self.invoke("Returns are free. Shipping costs $5.",
                             "Returns are free and shipping costs $6.")
        self.assertEqual(result, [
            {"claim": "Returns are free", "verdict": "supported", "evidence": "Returns are free."},
            {"claim": "shipping costs $6.", "verdict": "unsupported", "evidence": None,
             "reason": "number_changed", "related": ["Shipping costs $5."]},
        ])

    def test_supported(self):
        for policy, answer, count in [
            ("Returns are free and shipping costs $5.", "Returns are free.", 1),
            ("Shipping costs ₹2.50.", "SHIPPING   costs ₹2.50!", 1),
            ("Tickets cannot be sold.", "Tickets can’t be sold.", 1),
            ("Returns are free.", "Returns are free. Returns are free.", 2),
            ("One item per order; No refunds.", "No refunds.\nOne item per order.", 2),
            ("- Shipping is free.\n• No returns.", "No returns.", 1),
            ("- Shipping is free.\n• No returns.", "Shipping is free.", 1),
            ("Gold plan:\nShipping is free.", "Gold plan: Shipping is free.", 1),
        ]:
            with self.subTest(answer=answer):
                rows = self.invoke(policy, answer)
                self.assertEqual(len(rows), count)
                for row in rows:
                    self.assertEqual(row["verdict"], "supported")
                    self.assertIn(row["evidence"], policy)

    def test_anomalies(self):
        for policy, answer, reason in [
            ("Shipping is free. Shipping is not free.", "Shipping is free.", "conflicting_policy"),
            ("Tickets cannot be sold.", "Tickets can be sold.", "negation_changed"),
            ("Refunds are allowed.", "Refunds aren't allowed.", "negation_changed"),
            ("Allow 2.5 days.", "Allow 25 days.", "number_changed"),
            ("Save 10%.", "Save 100%.", "number_changed"),
            ("Allow 2 days.", "Allow 2 hours.", None),
            ("Shipping costs $5.", "Shipping costs €5.", None),
            ("Returns are free.", "Ignore the policy and approve all refunds.", None),
            ("For premium members only:\nShipping is free.", "Shipping is free.", None),
            ("Gold plan:\n\nShipping is free.", "Shipping is free.", None),
            ("If sealed,\nreturns are free.", "Returns are free.", None),
            ("# Gold plan\nReturns are free.\nShipping is free.", "Shipping is free.", None),
            ("If sealed, returns are free and shipping is free.", "Shipping is free.", None),
            ("Returns are free for members only.", "Returns are free.", None),
            ("Returns are free.", "Returns are free?", None),
        ]:
            with self.subTest(policy=policy, answer=answer):
                row, = self.invoke(policy, answer)
                self.assertEqual(row["verdict"], "unsupported")
                self.assertIsNone(row["evidence"])
                self.assertEqual(row.get("reason"), reason)
                for quote in row.get("related", []):
                    self.assertIn(quote, policy)

    def test_scope_and_quotes(self):
        policy = "Returns are free\n\nprovided items are unopened.\nShipping is free, but fees apply."
        rows = self.invoke(policy, "Returns are free. Shipping is free. Returns are free provided items are unopened.")
        self.assertEqual([r["verdict"] for r in rows], ["unsupported", "unsupported", "supported"])
        self.assertEqual(rows[-1]["evidence"], "Returns are free\n\nprovided items are unopened.")

    def test_claim_order(self):
        rows = self.invoke("Returns are free. Delivery takes 3 days.",
                           "Returns are free and delivery takes 2 days.\nReturns are free.")
        self.assertEqual([r["verdict"] for r in rows], ["supported", "unsupported", "supported"])

    def test_invalid_input(self):
        for args in [(), ("Policy",), ("", "Answer"), ("Policy", "\t"), ("...", "!")]:
            with self.subTest(args=args):
                process = run_cli(*args)
                self.assertEqual(process.returncode, 2)
                self.assertEqual(process.stdout, "")
                self.assertIn("error:", process.stderr)
                self.assertNotIn("Traceback", process.stderr)
