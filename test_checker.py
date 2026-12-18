import unittest

from checker import check

POLICY = "Members may pause delivery for 14 days. Gift cards are not refundable."


class GroundingTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ("supported", "Members may pause delivery for 14 days.", ["supported"]),
            ("invented", "Members receive a $5 credit.", ["unsupported"]),
            ("mixed", "Gift cards aren't refundable, but members earn points.",
             ["supported", "unsupported"]),
            ("contradiction", "Gift cards are refundable.", ["unsupported"]),
            ("off topic", "Saturn has rings.", ["unsupported"]),
        ]
        for name, answer, expected in cases:
            with self.subTest(name=name):
                self.assertEqual([r["verdict"] for r in check(POLICY, answer)], expected)

    def test_evidence_and_order(self):
        self.assertEqual(check(POLICY, "Gift cards aren't refundable. Shipping is free."), [
            {"claim": "Gift cards aren't refundable.", "verdict": "supported",
             "evidence": "Gift cards are not refundable."},
            {"claim": "Shipping is free.", "verdict": "unsupported", "evidence": None},
        ])

    def test_near_misses(self):
        for policy, answer in [
            (POLICY, "Members may pause delivery for 30 days."),
            ("Delivery costs $2.50.", "Delivery costs $250."),
            ("Exchanges are free if unopened.", "Exchanges are free."),
            ("Buyers pay sellers.", "Sellers pay buyers."),
        ]:
            with self.subTest(answer=answer):
                self.assertEqual(check(policy, answer)[0]["verdict"], "unsupported")

    def test_joined_claims(self):
        results = check("Returns are free. Shipping costs $5.",
                        "Returns are free and shipping costs $6.")
        self.assertEqual([r["verdict"] for r in results], ["supported", "unsupported"])

    def test_compound_quote(self):
        policy = "Returns are free and shipping costs $5."
        self.assertEqual([r["evidence"] for r in check(policy, policy)], [policy, policy])

    def test_blank_input(self):
        for inputs in [(" ", POLICY), (POLICY, "")]:
            with self.assertRaises(ValueError):
                check(*inputs)
