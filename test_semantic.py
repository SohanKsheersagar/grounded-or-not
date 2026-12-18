"""Exercise hybrid decision rules offline with controlled classifier predictions."""

import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import semantic
from checker import check, check_semantic

YES = {"entailment": .98, "neutral": .01, "contradiction": .01}
NO = {"entailment": .01, "neutral": .01, "contradiction": .98}
MAYBE = {"entailment": .94, "neutral": .05, "contradiction": .01}


class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.predict = Mock(return_value=YES)
        loader = patch.object(semantic, "load_predictor", return_value=self.predict)
        self.load = loader.start()
        self.addCleanup(loader.stop)

    def test_direct_never_loads_model(self):
        check("Returns are free.", "We waive the return fee.")
        self.load.assert_not_called()

    def test_pair_order_and_quote(self):
        policy = "Delivery is available. Returns are free."
        self.predict.side_effect = [MAYBE, YES]
        result = check_semantic(policy, "Delivery is available. We waive the return fee.")
        self.assertEqual(result[0], check(policy, "Delivery is available.")[0])
        self.assertEqual(result[1]["evidence"], "Returns are free.")
        self.assertEqual(result[1]["method"], "nli")
        self.predict.assert_called_with("Returns are free.", "We waive the return fee.")
        self.assertEqual(self.predict.call_count, 2)

    def test_uncertainty_and_conflicts_veto(self):
        for scores in [[MAYBE, MAYBE], [YES, NO], [NO, YES], [YES, None]]:
            with self.subTest(scores=scores):
                self.predict.side_effect = scores
                row, = check_semantic("Returns are free. Refunds are available.",
                                      "We waive the return fee.")
                self.assertEqual(row["verdict"], "unsupported")
                self.assertIsNone(row["evidence"])

    def test_even_confident_model_cannot_override_guards(self):
        for reference, answer in [
            ("Support is available daily.", "Support is available around the clock."),
            ("We accept gift cards.", "We issue gift cards."),
            ("Customers can read invoices.", "Customers can edit invoices."),
            ("Refunds are available.", "Refunds are instant."),
            ("We replace defective products.", "We replace all products."),
            ("Shipping costs $5.", "Shipping costs $6."),
            ("Gift cards are refundable.", "Gift cards aren't refundable."),
            ("Shipping is free.", "Is shipping free?"),
            ("Returns are free if unopened.", "We waive the return fee."),
            ("Gold customers\nShipping is free.", "We waive shipping charges."),
            ("Returns are free, but exceptions apply.", "We waive the return fee."),
            ("Delivery takes 14 days.", "The package arrives tomorrow."),
            ("Returns are free. Returns are not free.", "We waive the return fee."),
        ]:
            with self.subTest(answer=answer):
                self.assertEqual(check_semantic(reference, answer), check(reference, answer))
        self.predict.assert_not_called()


class SetupTests(unittest.TestCase):
    def test_absent_model_is_explicit(self):
        with patch.object(semantic, "MODEL_DIR", Path("missing-test-model")):
            with self.assertRaisesRegex(RuntimeError, "Missing local NLI"):
                semantic.load_predictor.__wrapped__()


@unittest.skipUnless((semantic.MODEL_DIR / "onnx/model.onnx").is_file(), "optional model absent")
class LocalModelTests(unittest.TestCase):
    def test_real_paraphrase(self):
        policy = "We accept damaged items."
        answer = "Damaged items are accepted."
        self.assertEqual(check(policy, answer)[0]["verdict"], "unsupported")
        row, = check_semantic(policy, answer)
        self.assertEqual(row["evidence"], policy)
        self.assertEqual(row["method"], "nli")
        self.assertGreaterEqual(row["entailment_score"], semantic.THRESHOLD)

    def test_near_misses_and_length(self):
        for policy, claim in [
            ("We accept exchanges.", "We accept returns."),
            ("Support is available daily.", "Support is available around the clock."),
            ("Returns are free.", "very " * 513 + "free."),
        ]:
            with self.subTest(policy=policy):
                self.assertEqual(check_semantic(policy, claim)[0]["verdict"], "unsupported")
