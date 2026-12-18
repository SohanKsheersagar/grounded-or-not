"""Regression checks for evidence boundaries and conflict reporting."""

import unittest

from checker import check
from wording import normalize


class ReviewTests(unittest.TestCase):
    def assertMatch(self, policy, answer, supported=True):
        row, = check(policy, answer)
        self.assertEqual(row["verdict"], "supported" if supported else "unsupported")
        if supported:
            self.assertIn(row["evidence"], policy)
        else:
            self.assertIsNone(row["evidence"])

    def test_wrapped_restrictions(self):
        for suffix in ["provided items are unopened", "until Friday", "while supplies last",
                       "in the EU only", "on orders over $50", "excluding gift cards",
                       "for Gold customers only", "subject to approval", "without a receipt"]:
            for separator in [" ", "\n", "\n\n"]:
                with self.subTest(suffix=suffix, separator=separator):
                    policy = "Returns are free" + separator + suffix + "."
                    self.assertMatch(policy, "Returns are free.", False)
                    self.assertMatch(policy, "Returns are free " + suffix + ".")

    def test_caveats(self):
        for promise, tail in [
            ("Returns are free", "but exceptions apply"),
            ("Returns are free", "but exclusions apply"),
            ("Returns are free", "but fees apply"),
            ("Refunds are free", "but this policy is suspended"),
            ("Refunds take 14 days", "and approval is required"),
            ("Returns are free", "and a receipt is necessary"),
        ]:
            with self.subTest(tail=tail):
                policy = f"{promise}, {tail}."
                self.assertMatch(policy, promise + ".", False)
                self.assertMatch(policy, policy)

    def test_scope_ends(self):
        policy = "Returns are free\nfor Gold customers only.\nShipping is free."
        self.assertMatch(policy, "Returns are free for Gold customers only.")
        self.assertMatch(policy, "Shipping is free.")
        self.assertMatch("Gold plan:\nShipping is free.\n---\nReturns are free.", "Returns are free.")

    def test_headings(self):
        for title in ["Members only", "For Gold members.", "For our Gold customers",
                      "Gold tier", "Annual plans", "Members", "# Gold plan", "Gold customers"]:
            with self.subTest(title=title):
                policy = title + "\n- Shipping is free.\n- Returns are free."
                self.assertMatch(policy, "Shipping is free.", False)
                self.assertMatch(policy, "Returns are free.", False)
                self.assertMatch(policy, title.lstrip("# ").rstrip(".") + ": Shipping is free.")

    def test_sentence_boundaries(self):
        for policy, fragment in [
            ("Returns are free (e.g. unopened items).", "unopened items)."),
            ("Dr. Smith approves returns.", "Smith approves returns."),
            ("See sec. 2 for details.", "2 for details."),
            ("Trash cans and returns are free.", "Trash cans."),
            ("Returns are free?", "Returns are free?"),
        ]:
            with self.subTest(policy=policy):
                self.assertMatch(policy, fragment, False)
        self.assertMatch("1. Returns are free.\n2. Shipping costs $5.", "1. Returns are free.")
        self.assertMatch("Need help? Returns are free.", "Returns are free.")
        rows = check("Returns are free.", "Can I return items? Returns are free.")
        self.assertEqual([r["verdict"] for r in rows], ["unsupported", "supported"])

    def test_equivalences_before_splitting(self):
        policy = "Members may pause delivery for 14 days. Shipping costs $5."
        answer = "Members may pause delivery for two weeks and shipping costs $5."
        for ref, text in [(policy, answer), (answer, policy)]:
            with self.subTest(ref=ref):
                self.assertEqual([r["verdict"] for r in check(ref, text)], ["supported"] * 2)
        for policy, claim in [
            ("Shipping costs $5.00, tax extra.", "Shipping costs $5, tax extra."),
            ("Orders over $1,000.00 ship free.", "Orders over $1,000 ship free."),
            ("Refunds take 14 calendar days.", "Refunds take two weeks."),
            ("Refunds take thirteen weeks.", "Refunds take 91 days."),
            ("Members can pause and delete deliveries.", "Members can pause deliveries."),
            ("Gold plan members can pause and resume deliveries.", "Gold plan members can resume deliveries."),
        ]:
            with self.subTest(policy=policy):
                self.assertMatch(policy, claim)
        self.assertMatch("Refunds take 7 days.", "Refunds take 1 weeks.", False)
        self.assertEqual(normalize("Returns do not cost nothing."), "returns do not cost nothing")

    def test_negations(self):
        for policy, answer in [
            ("Members do not earn points.", "Members earn points."),
            ("Gift cards don't expire.", "Gift cards expire."),
            ("Shipping doesn't cost $5.", "Shipping costs $5."),
            ("Gift cards never expire.", "Gift cards expire."),
            ("No refunds are allowed.", "Refunds are allowed."),
        ]:
            with self.subTest(policy=policy):
                self.assertEqual(check(policy, answer)[0].get("reason"), "negation_changed")
                self.assertEqual(check(answer, policy)[0].get("reason"), "negation_changed")

    def test_all_conflicts(self):
        facts = ["Shipping costs $5.", "Shipping costs $6.", "Shipping costs $7.",
                 "Shipping does not cost $5."]
        for order in (facts, facts[::-1]):
            row, = check(" ".join(order), facts[0])
            self.assertEqual(row["reason"], "conflicting_policy")
            self.assertCountEqual(row["related"], facts)

    def test_identifiers(self):
        for prefix in ["Option {}", "Zone {}", "Version {}", "Plan{}", "{}-day"]:
            with self.subTest(prefix=prefix):
                claim = prefix.format(1) + " shipping costs $5."
                self.assertMatch(claim + " " + prefix.format(2) + " shipping costs $6.", claim)

    def test_prefer_exact_quote(self):
        answer = "Returns are free."
        for policy in [answer + "\nReturns cost nothing.", "Returns cost nothing.\n" + answer]:
            self.assertEqual(check(policy, answer)[0]["evidence"], answer)

    def test_input_types(self):
        for args in [(None, "Hello"), ("Hello", 12)]:
            with self.subTest(args=args), self.assertRaises(TypeError):
                check(*args)

    def test_wrapping_does_not_change_scope(self):
        for policy in ["Returns are free\nbut exceptions apply.",
                       "Returns are free,\nbut this policy is suspended.",
                       "Returns are free\nfor the first order\nonly.",
                       "Gold members:\nReturns are free\nprovided items are sealed."]:
            with self.subTest(policy=policy):
                self.assertMatch(policy, "Returns are free.", False)
        self.assertMatch("Returns are free\nShipping costs $5.", "Returns are free.")
        self.assertMatch("Gold members:\nReturns are free.\n\nShipping costs $5.", "Shipping costs $5.")
        self.assertMatch("Shipping is free.\n# Gold plan\nReturns are free.", "Returns are free.", False)

    def test_shared_conditions_and_labels(self):
        self.assertMatch("Members can pause and resume deliveries if eligible.",
                         "Members can resume deliveries.", False)
        self.assertMatch("Zone 1 shipping costs $5. Zone 1 shipping costs $6.",
                         "Zone 1 shipping costs $5.", False)
        self.assertMatch("1. Returns are free.\n2. Shipping costs $5.", "Shipping costs $5.")
        self.assertMatch("Returns are free.\nShipping costs $5.", "1) Returns are free.")
        self.assertMatch("Shipping costs $5.", "Shipping costs $5.001.", False)
        self.assertMatch("Shipping is free for members.", "Shipping is free for members.")
        self.assertMatch("Returns are free for members.", "Returns are free.", False)
        self.assertMatch("Delivery takes 1 day.", "Delivery takes 2 days.", False)
        self.assertMatch("No refunds are allowed.", "Refunds are allowed.", False)

    def test_reflow(self):
        for rule in ["Returns are free provided items are unopened.",
                     "Shipping is free for Gold members only.",
                     "Returns are free, but exceptions apply.",
                     "Refunds take 14 days, and approval is required."]:
            words = rule.split()
            for i in range(1, len(words)):
                wrapped = " ".join(words[:i]) + "\n" + " ".join(words[i:])
                with self.subTest(wrapped=wrapped):
                    self.assertMatch(wrapped, rule)
                    self.assertMatch(rule, wrapped)

    def test_other_restrictions(self):
        for tail in ["but processing charges may apply.", "but membership is mandatory.",
                     "but the offer is revoked.", "and prior authorization is needed."]:
            with self.subTest(tail=tail):
                self.assertMatch("Returns are free, " + tail, "Returns are free.", False)
