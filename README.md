# Grounded or not

Check a support answer against a policy. Runs offline with Python 3.9+ and the standard library.

## Try it

From the repository root, run

```sh
python3 checker.py 'Returns are free. Shipping costs $5.' 'Returns are free and shipping costs $6.'
```

| Claim | Verdict | Policy evidence |
| --- | --- | --- |
| Returns are free | supported | Returns are free. |
| shipping costs $6. | unsupported | null |

The CLI prints JSON. In Python, call `from checker import check` and use `check(reference, answer)` for the same list of dictionaries. Both inputs must contain text.

**Supported** means a policy statement matches after normalization. **Unsupported** means the checker found no match. A reviewer still needs to distinguish a contradiction from missing evidence or a paraphrase.

## Check the examples

```sh
python3 -m unittest -v
```

[test_checker.py](test_checker.py) contains the example policies, answers and expected verdicts. The mixed gift card example checks that a correct refund rule cannot hide an invented reward.

[test_cli.py](test_cli.py) starts a fresh Python process for each scenario. It checks JSON output, claim order, policy quotes, diagnostic reasons and invalid arguments. Exit code 0 means the check completed, including answers with unsupported claims. Invalid input exits with 2.

## How it works

1. Split short English statements at line breaks and whitespace after periods, exclamation marks or semicolons. Split simple clauses joined by “and” or “but” on both sides of the comparison. Keep likely conditions together.
2. Keep recognized policy headings with their following paragraph. This prevents a premium-only benefit from automatically becoming a general promise. For reliable results, write each fact with its own conditions on one line.
3. Normalize case, whitespace, bullet markers, trailing punctuation and common negative contractions. Match the ordered wording and return the source quote.
4. Check for near matches. A diagnostic never upgrades a claim to supported.

| Optional reason | Meaning |
| --- | --- |
| `number_changed` | The same wording has different digits, such as $5 versus $6 in the demo. |
| `negation_changed` | Removing “not” makes the two statements match. |
| `conflicting_policy` | A match and a possible conflict in number or negation appear together. Review both. |

When a reason is present, `related` contains policy quotes for review. Unsupported claims always have null evidence. An unmatched claim can have no reason, for example a switch from days to hours.

## Different wording

[Word rules](wording.py) handle a few common equivalences. Try this example.

```sh
python3 checker.py 'Returns are free. Refunds take 14 days.' 'Returns cost nothing. Refunds take two weeks. Refunds take three weeks.'
```

The first two claims match. The third changes the duration. The checker treats a week as seven calendar days in recognized duration phrases and preserves “business days” as a distinct unit. It also expands simple permissions like “Members can pause and resume deliveries” into two reconstructed claims. Evidence retains the source wording.

[Regression tests](test_regressions.py) pair equivalent phrases with near misses, including missing conditions, conflicting fees, and different plans.

## Where it fails

- “We waive the return fee” may still miss “Returns are free.” Unrecognized paraphrases need review.
- An unfamiliar heading or a condition across paragraphs can lose its scope. A whole headed paragraph may also be too broad to match one valid benefit.
- Similar numeric statements can list legitimate alternatives. A conflict flag asks the reviewer to resolve them. The checker does not interpret precedence or policy versions.

With more time, I’d evaluate a local entailment model on labeled paraphrases and near misses. I’d track both missed matches and false approvals before allowing it to influence verdicts.

See the [implementation plan](docs/plan.md) and [change history](changelog.md).
