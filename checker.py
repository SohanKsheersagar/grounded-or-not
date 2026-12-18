"""Check short English support answers against a policy, one claim at a time."""

import argparse
import json
import re
from collections import defaultdict

from parsing import claims
from wording import normalize

NEGATIVE = re.compile(r"^(?:no )|\b(?:(?:do|does) )?(?:not|never)\b *")
# Keep identifiers and compound modifiers fixed when comparing measurements.
VALUE = re.compile(
    r"\b(?:plan|tier|level|option|zone|version) *\d+\b|\b\d+-\w+|(\d+(?:[.,]\d+)*)"
)


def numeric_shape(text):
    return VALUE.sub(lambda m: "<number>" if m[1] else m[0], text)


def polarity_shape(text):
    # Remove auxiliary negation and account for third-person singular agreement.
    text = re.sub(r"\bdoes not (\w+)", r"\1s", text)
    return NEGATIVE.sub("", text)


def assess(claim, facts):
    unsupported = {"verdict": "unsupported", "evidence": None}
    if claim.endswith("?"):
        return unsupported

    key = normalize(claim)
    matches = facts.get(key, [])
    opposite, changed = [], []
    positive = polarity_shape(key)
    shape = numeric_shape(key)
    for fact, sources in facts.items():
        if fact == key:
            continue
        if polarity_shape(fact) == positive:
            opposite.extend(sources)
        elif shape != key and numeric_shape(fact) == shape:
            changed.extend(sources)

    if opposite or changed:
        reason = "negation_changed" if opposite else "number_changed"
        return {**unsupported, "reason": "conflicting_policy" if matches else reason,
                "related": list(dict.fromkeys(matches + opposite + changed))}
    if matches:
        quote = min(matches, key=lambda source: (source != claim, len(source)))
        return {"verdict": "supported", "evidence": quote}
    return unsupported


def _evaluate(reference, answer):
    if not isinstance(reference, str) or not isinstance(answer, str):
        raise TypeError("Reference and answer must be strings.")
    if not all(any(c.isalnum() for c in text) for text in (reference, answer)):
        raise ValueError("Reference and answer must contain letters or numbers.")
    facts = defaultdict(list)
    for fact, source in claims(reference):
        if not fact.endswith("?"):
            facts[normalize(fact)].append(source)
    rows = [{"claim": claim, **assess(claim, facts)} for claim, _ in claims(answer)]
    if not rows:
        raise ValueError("Provide an answer with at least one claim.")
    return facts, rows


def check(reference: str, answer: str) -> list[dict]:
    """Return ordered claims with a verdict and the matching policy quote, if any."""
    return _evaluate(reference, answer)[1]


def check_semantic(reference: str, answer: str) -> list[dict]:
    """Apply local NLI to eligible unresolved claims after direct verification."""
    from semantic import review

    facts, rows = _evaluate(reference, answer)
    evidence = [source for key, quotes in facts.items()
                if assess(key, facts)["verdict"] == "supported" for source in quotes]
    return review(evidence, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", help="Policy text")
    parser.add_argument("answer", help="Answer to check")
    parser.add_argument("--semantic", action="store_true", help="Use the optional local NLI model")
    args = parser.parse_args()
    evaluate = check_semantic if args.semantic else check
    try:
        print(json.dumps(evaluate(args.reference, args.answer), indent=2, ensure_ascii=False))
    except (ValueError, RuntimeError) as error:
        parser.error(str(error))
