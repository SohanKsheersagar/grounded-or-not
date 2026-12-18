"""Paired checks for wording changes and small but material policy changes."""

import unittest

from checker import check


class RegressionTests(unittest.TestCase):
    def test_equivalent_wording(self):
        for policy, answer in [
            ("Returns are free.", "Returns cost nothing."),
            ("Shipping costs nothing.", "Shipping is free."),
            ("Refunds take 14 days.", "Refunds take two weeks."),
            ("Refunds take one week.", "Refunds take 7 days."),
            ("Members can pause and resume deliveries.", "Members can pause deliveries."),
            ("Members can pause and resume deliveries.", "Members can resume deliveries."),
            ("Gold customers\nShipping is free.", "Gold customers: Shipping is free."),
        ]:
            with self.subTest(answer=answer):
                row, = check(policy, answer)
                self.assertEqual(row["verdict"], "supported")
                self.assertEqual(row["evidence"], policy)

    def test_shared_object_mixed(self):
        rows = check("Members can pause deliveries.", "Members can pause and resume deliveries.")
        self.assertEqual([r["claim"] for r in rows],
                         ["Members can pause deliveries.", "Members can resume deliveries."])
        self.assertEqual([r["verdict"] for r in rows], ["supported", "unsupported"])

    def test_numeric_conflict(self):
        policy = "Shipping costs $5. Shipping costs $6."
        for amount in (5, 6):
            with self.subTest(amount=amount):
                row, = check(policy, f"Shipping costs ${amount}.")
                self.assertEqual(row["verdict"], "unsupported")
                self.assertEqual(row["reason"], "conflicting_policy")
                self.assertCountEqual(row["related"], ["Shipping costs $5.", "Shipping costs $6."])

    def test_preserve_qualifications(self):
        for policy, answer in [
            ("Gold customers\nShipping is free.", "Shipping is free."),
            ("Shipping is free\nfor Gold customers only.", "Shipping is free."),
            ("Returns are free if unused.", "Returns cost nothing."),
            ("Shipping is not free.", "Shipping costs nothing."),
            ("Refunds take 14 business days.", "Refunds take two weeks."),
            ("Refunds take 14 days.", "Refunds take up to two weeks."),
            ("Refunds take 14 days.", "Refunds take 1.2 weeks."),
            ("Refunds take 14 days.", "Refunds take 1-2 weeks."),
            ("Members can pause and resume deliveries if eligible.", "Members can pause deliveries."),
            ("Members cannot pause and resume deliveries.", "Members can resume deliveries."),
            ("Shipping costs $5.", "Shipping costs $-5."),
        ]:
            with self.subTest(policy=policy, answer=answer):
                row, = check(policy, answer)
                self.assertEqual(row["verdict"], "unsupported")
                self.assertIsNone(row["evidence"])

    def test_independent_rules(self):
        for policy, claim in [
            ("Shipping is free.\nIf unopened, returns are free.", "Shipping is free."),
            ("Plan 1 costs $5. Plan 2 costs $6.", "Plan 1 costs $5."),
            ("Shipping costs $5. Shipping costs $5.00.", "Shipping costs $5."),
        ]:
            with self.subTest(policy=policy):
                row, = check(policy, claim)
                self.assertEqual(row["verdict"], "supported")
