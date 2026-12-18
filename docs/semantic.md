# Optional semantic check

The default checker needs only Python. This second mode uses CPU inference with the [MiniLM NLI cross-encoder](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768) to compare a policy passage (premise) and one claim (hypothesis). Text stays on the machine. There is no hosted inference or API key.

## Setup

From the repository root, use Python 3.12 in a virtual environment. The initial download needs network access and about 315 MiB for the model files.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-semantic.txt
hf download cross-encoder/nli-MiniLM2-L6-H768 onnx/model.onnx tokenizer.json config.json --revision b95119ce93d3e065de6214e38cd4a97b0f2f2c6d --local-dir .nli
```

Run offline after setup.

```sh
python3 checker.py --semantic 'We accept damaged items. Shipping costs $5.' 'Damaged items are accepted. Shipping costs $6.'
python3 -m unittest -v
python3 benchmark.py
```

The first claim should have `method` set to `nli` and quote “We accept damaged items.” The second should keep `number_changed`. In Python use `from checker import check_semantic` and call `check_semantic(reference, answer)`.

## Decision rule

- Keep direct matches and explicit conflict diagnostics. Skip questions, numbers, common restrictions, negations and other high-risk wording listed in [semantic.py](../semantic.py).
- For each remaining claim, compare eligible policy passages. Skip pairs differing by a single word. A pair longer than 512 tokens blocks approval so a condition cannot be truncated.
- Accept the strongest eligible passage with entailment score at least 0.98 unless another evaluated passage scores at least 0.5 for contradiction. These are heuristic cutoffs. Scores are uncalibrated.
- Unresolved claims remain unsupported. An absent model causes an explicit setup error. The default command still works.

## Evaluation

[benchmark.py](../benchmark.py) prints every mismatch and exits nonzero on false approvals. Run `python3 benchmark.py --direct-only` without model files. The 44 hand-labeled cases include 17 supported claims and 27 unsupported claims.

| Mode | Correctly supported | Missed support | False approvals |
| --- | ---: | ---: | ---: |
| Direct | 2 | 15 | 0 |
| Semantic | 11 | 6 | 0 |

These are regression results. All three sets informed development, so these numbers cannot estimate accuracy on unseen policies. The initial 0.95 cutoff accepted returns based on exchanges. Raising the cutoff still confused daily service with round-the-clock service and accepting gift cards with issuing them. Timing and single-word guards caught these errors but also reject valid synonyms like “complimentary” and “free.”

The model can still approve a false paraphrase. It sees only eligible passages and cannot repair earlier parsing mistakes. Comparing all passage pairs is intended for short policies. The next evaluation should freeze the rules and collect a separate, independently labeled set.
