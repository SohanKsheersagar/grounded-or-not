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

## Release checklist

- Run the tests and demo described in the README.
- Review tracked files and commit identity for private information.
- Publish the repository and verify anonymous access before sharing its URL.
- Review the implementation personally before making the application declaration.
