# Working agreement

- Start each session by reading the Ponytail skill at `~/.codex/skills/ponytail/SKILL.md` or the installed skill of that name. Apply it throughout. Prefer the smallest complete change and keep files under 200 lines.
- Read README.md, docs/plan.md and changelog.md before editing. Record meaningful changes and verification in changelog.md in the same change. Keep examples and docs consistent with behavior.
- Keep the checker deterministic and offline. Add a regression case for changes to claim boundaries or verdicts. Run `python3 -m unittest -v` and the README demo before handoff.
- Inspect the Git diff and file list before committing. Use synthetic examples only. Keep credentials, application screenshots, personal data and employer materials out of Git.
