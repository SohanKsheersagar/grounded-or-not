# Grounded or not

Check a support answer against a policy. The default mode runs offline with Python 3.9+ and the standard library.

## Try it

From the repository root, run

```sh
python3 checker.py 'Returns are free. Shipping costs $5.' 'Returns are free and shipping costs $6.'
```

| Claim | Verdict | Policy evidence |
| --- | --- | --- |
| Returns are free | supported | Returns are free. |
| shipping costs $6. | unsupported | null |

The second row also has `reason` set to `number_changed` and `related` containing “Shipping costs $5.” The CLI prints JSON. In Python, call `from checker import check` and use `check(reference, answer)` for the same list of dictionaries. Both inputs must be strings containing letters or numbers. The answer must include at least one claim. Questions return unsupported and cannot serve as evidence.

**Supported** in direct mode means a policy statement matches after normalization. **Unsupported** means the checker found no match. A reviewer still needs to distinguish a contradiction from missing evidence or a paraphrase.

## Optional paraphrase check

Use `check_semantic(reference, answer)` or `--semantic` for a second pass with a local Natural Language Inference (NLI) model. For example, “Damaged items are accepted” matches “We accept damaged items.” The direct checker misses that change in wording.

See [setup and benchmark results](docs/semantic.md). The optional model runs locally after download. The standard command needs no installation.

## Check the examples

```sh
python3 -m unittest -v
```

[test_checker.py](test_checker.py) contains the example policies, answers and expected verdicts. The mixed gift card example checks that a correct refund rule cannot hide an invented reward.

[test_cli.py](test_cli.py) starts a fresh Python process for each scenario. It checks JSON output, claim order, policy quotes, diagnostic reasons and invalid arguments. Exit code 0 means the check completed, including answers with unsupported claims. Invalid input exits with 2.

## How it works

1. [Parse the document](parsing.py) into logical lines. Keep unfinished conditions together across line breaks. Attach Markdown, colon and short audience headings to the following paragraph. A new heading or a horizontal rule closes that scope.
2. Separate list markers and sentences, protecting common abbreviations. Split joined claims only when both parts look independent. A caveat like “but exceptions apply” stays with the promise.
3. Compare [normalized wording](wording.py) while keeping the original passage for evidence. When several passages match, prefer the exact quote.
4. [Check all matching and conflicting passages](checker.py) before returning a verdict. Numbered plan and zone labels stay distinct from amounts.

Try a scope check with `python3 checker.py 'Returns are free, but fees apply.' 'Returns are free.'`. The result is unsupported because the answer drops a caveat. [Boundary tests](test_review.py) cover this case, alternative wording, line wrapping and conflict handling.

| Optional reason | Meaning |
| --- | --- |
| `number_changed` | The same wording has different digits, such as $5 versus $6 in the demo. |
| `negation_changed` | The statements differ by a recognized negation such as “do not” or “never”. |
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
- An unfamiliar heading or a condition across paragraphs can lose its scope. A heading quote can include earlier lines of the same paragraph.
- Unfamiliar joined clauses stay together. A mixed answer may get a single unsupported verdict. Write one complete statement per line with its conditions when possible.
- Similar numeric statements can list legitimate alternatives. A conflict flag asks the reviewer to resolve them. The checker does not interpret precedence or policy versions.

With more time, I’d freeze the rules and compare both modes on independently labeled customer questions, especially cases that drop an eligibility condition.

See the [implementation plan](docs/plan.md) and [change history](changelog.md).
