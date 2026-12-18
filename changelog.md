# Changelog

## 2026-12-18

- Initialized the project with Ponytail working instructions and a one-hour implementation plan.
- Added the offline Python function and JSON CLI with per-claim evidence.
- Added five example scenarios and regression checks for evidence, amounts, conditions, word order, joined clauses and blank inputs.
- Removed the proposed “may” to “can” substitution because it can change meaning.
- Verified the unittest suite and the mixed shipping example locally.

## Follow-up review

- Reproduced false approvals for scoped benefits, opposing policy statements and punctuation-only input. Added guards and tests for all three.
- Split simple compound policy statements and answers consistently. Added diagnostic reasons and related quotes for number and negation changes.
- Added 29 CLI scenarios and updated the plan and README with remaining limitations.
- Verified all 11 test methods and the README demo from a clean local clone.

## Wording and conflict review

- Reproduced 12 failures involving paraphrases, shared actions, membership scopes and price conflicts. Added guarded wording rules and preserved source quotes.
- Reproduced and fixed three further rejections involving separate sentences, plan IDs and equivalent currency formatting.
- Verified 16 test methods including 29 CLI scenarios and 24 wording and scope regression cases. Ran both README examples.
