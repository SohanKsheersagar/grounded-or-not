# Grounded or not

A support reviewer needs to see exactly which statement needs checking. A single score for the answer would hide an invented promise beside a correct one.

## Implementation plan

| Budget | Work | Acceptance check |
| --- | --- | --- |
| 10 min | Define the function and write original policy examples with expected verdicts. | Include fully supported, unsupported and mixed answers. |
| 20 min | Split short statements and compare normalized wording against individual policy statements. | Preserve claim order, numbers, negation and conditions. Cite the source of each match. |
| 10 min | Expose the same function through a CLI with JSON output. | One command works offline. Blank input produces a useful error. |
| 10 min | Run examples and challenge the matcher with near misses. | A changed deadline, reversed permission and unrelated claim all fail support. |
| 10 min | Document limits and a next improvement. Review the public file list and run the demo from a clean checkout. | A reviewer can reproduce results without setup beyond Python. |

## Decisions

Use two verdicts. Unsupported means the checker could not establish support. Contradictions and unrelated statements both warrant review. Treat mixed as a sequence of different verdicts.

Compare whole statements in order. A word overlap score can stay high when a single word changes a promise. Allow a small set of equivalent phrases and keep the remaining wording intact.

Defer missing-fact detection. Without a customer question or explicit list of required facts, the checker cannot tell which policy details an answer needs to include.

## Revision after end-to-end testing

The first version passed its function tests, yet approved a premium-only promise without its heading. It also accepted punctuation as evidence and missed a correct claim embedded in a compound policy. These failures changed the acceptance checks.

| Risk | Revised check |
| --- | --- |
| False approval | Reject empty or punctuation-only input, keep recognized headings attached, flag opposing negations even if one sentence matches exactly. |
| Hidden error in a mixed answer | Split simple independent clauses on both sides. Verify each verdict, its position and the original quote. |
| Unexplained rejection | Add optional reasons and related quotes for changed numbers and negation. Keep two verdicts. |
| CLI behaves differently from function | Launch the actual program and verify JSON, error text and exit codes. Repeat from a clean clone. |

Keep the checker offline. An API would introduce credentials and network access for a task whose acceptance checks are reproducible locally. The trade-off is limited paraphrase coverage. Treat unsupported claims as a review queue.

## Wording review

The brief allows deterministic checks and places no vocabulary restriction on answers. Accept narrow, testable equivalences while keeping the source quote. Test each change against a similar sentence that changes a number, scope or permission. Include conflicting prices and separate tier identifiers. Use unsupported for unresolved claims and explain that reviewers must check them.

The [optional semantic mode](semantic.md) checks whether a specific policy passage entails an unresolved claim. Similarity alone is insufficient because a reversed permission can be nearly identical in wording.

## Scope and evidence review

Three stages share one contract. Parsing produces a claim and an original passage. Normalization produces a comparison key without changing the passage. Assessment retains every quote for each key and gathers conflicting evidence before selecting a verdict.

The acceptance test for wrapping is to insert a line break at each word boundary of a qualified statement. The full statement must still match, and a shortened promise must remain unsupported. Check both policy and answer parsing. Test negative and numeric conflicts in different orders so a change in source order cannot hide a warning.

## Release checklist

- Run the tests and demo described in the README.
- Review tracked files and commit identity for private information.
- Publish the repository and verify anonymous access before sharing its URL.
- Review the implementation personally before making the application declaration.
