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
| `conflicting_policy` | Both the claim and a version with different negation appear in the policy. Review both. |

When a reason is present, `related` contains policy quotes for review. Unsupported claims always have null evidence. An unmatched claim can have no reason, for example a switch from days to hours.

## Where it fails

- “Returns cost nothing” misses “Returns are free.” Equivalent paraphrases can require human review.
- “Members can pause and resume deliveries” shares a subject. The checker treats it as one claim. An entire headed paragraph can also be too broad to match a single valid benefit.
- An unmarked heading like “Gold customers” on its own line can lose its scope. A following “Shipping is free” may be approved for everyone. Use explicit conditions in each statement.
- The conflict check covers simple negation. If a policy lists both $5 and $6 for shipping, an exact $5 match can still pass. The checker cannot resolve which rule applies.

With more time, I’d build a labeled set of policies with multiple membership tiers and measure how often changing or dropping the tier leads to false approval. I’d use those cases to improve how the checker carries conditions across sentences.

See the [implementation plan](docs/plan.md) and [change history](changelog.md).
