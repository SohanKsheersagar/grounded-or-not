"""Check short English support answers against a policy, one claim at a time."""

import argparse
import json
import re

BOUNDARY = re.compile(r"(?<=[.!;])\s+|\n+")
# shortcut: recognize simple independent clauses only. Use a parser for shared subjects.
CLAUSE = re.compile(
    r",?\s+(?:and|but)\s+(?=[\w'-]+(?:\s+[\w'-]+){0,3}\s+"
    r"(?:is|are|can|may|must|will|has|have|earn|receive|costs?)\b)",
    re.IGNORECASE,
)


def statements(text):
    return [part.strip() for part in BOUNDARY.split(text.strip()) if part.strip()]


def normalize(text):
    text = " ".join(text.casefold().replace("’", "'").split()).rstrip(".!;")
    text = text.replace("can't", "cannot").replace("won't", "will not")
    return text.replace("n't", " not")


def check(reference: str, answer: str) -> list[dict]:
    """Return ordered claims with a verdict and the matching policy quote, if any."""
    if not reference.strip() or not answer.strip():
        raise ValueError("Reference and answer must both contain text.")

    evidence = {normalize(line): line for line in statements(reference)}
    results = []
    for sentence in statements(answer):
        whole_quote = evidence.get(normalize(sentence))
        for claim in CLAUSE.split(sentence):
            quote = whole_quote or evidence.get(normalize(claim))
            results.append({
                "claim": claim,
                "verdict": "supported" if quote else "unsupported",
                "evidence": quote,
            })
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", help="Policy text")
    parser.add_argument("answer", help="Answer to check")
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.reference, args.answer), indent=2, ensure_ascii=False))
    except ValueError as error:
        parser.error(str(error))
