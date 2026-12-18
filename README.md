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

## How it works

1. Split policy and answer text at line breaks or whitespace following a period, exclamation mark or semicolon. For best results, write one fact per line.
2. Split answer clauses joined by “and” or “but” when the next phrase resembles a short subject followed by a recognized verb.
3. Normalize case, whitespace, trailing punctuation and common negative contractions. Look up the full answer sentence first, then each claim if needed. Return the original matching policy sentence as evidence.

## Where it fails

- “Returns cost nothing” misses “Returns are free.” This sacrifices paraphrase coverage to keep changed amounts and dropped conditions visible.
- “Members can pause and resume deliveries” shares a subject. The checker treats it as one claim. A compound policy sentence can also fail to match its individual clauses.
- Line breaks can separate a condition from a promise. If “For premium members only” is a heading above “Shipping is free”, the checker may incorrectly support free shipping for everyone.

With more time, I’d preserve section headings alongside each fact and test the same promise under different membership tiers. This targets a false positive that could cost a customer money.

See the [implementation plan](docs/plan.md) and [change history](changelog.md).
