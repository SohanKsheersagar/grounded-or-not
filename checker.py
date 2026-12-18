"""Check short English support answers against a policy, one claim at a time."""

import argparse
import json
import re

BOUNDARY = re.compile(r"(?<=[.!;])\s+|\n+")
JOIN = re.compile(r",?\s+(?:and|but)\s+", re.I)
VERB = re.compile(
    r"\b(?:is|are|can|cannot|may|must|will|has|have|earn|receive|cost|take|"
    r"arrive|ship|apply|include|require|pay|expire|last|need|offer|allow)s?\b", re.I
)
SCOPE = re.compile(
    r"\b(?:if|unless|except|only|when|provided|until|while|for(?!\s+\d)|neither|either)\b|:", re.I
)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
NEGATION = re.compile(r"\bnot\b\s*")


def normalize(text):
    text = " ".join(text.lower().replace("’", "'").split()).rstrip(".!;")
    text = re.sub(r"^[-*•]\s+", "", text)
    text = text.replace("can't", "cannot").replace("won't", "will not")
    return re.sub(r"\bcannot\b", "can not", text.replace("n't", " not"))


def statements(text):
    parts = [part.strip() for part in BOUNDARY.split(text.strip())]
    return [part for part in parts if any(c.isalnum() for c in part)]


def clauses(sentence):
    # shortcut: keep potentially scoped clauses together until we have a syntax parser.
    parts = JOIN.split(sentence)
    if SCOPE.search(sentence):
        return [sentence]
    # A verb at the start of the second part likely shares the first subject.
    for part in parts:
        verb = VERB.search(normalize(part))
        if not verb or verb.start() == 0:
            return [sentence]
    return parts


def is_heading(line):
    line = line.strip()
    return (line.endswith((":", ",")) or line.startswith("#")
            or bool(re.match(r"^for\b.*\bonly[.!]?$", line, re.I)))


def policy_facts(reference):
    # A heading scopes the following paragraph, even across a blank separator.
    section = []
    has_body = False
    for line in reference.splitlines(keepends=True):
        if section and (is_heading(line) or (has_body and not line.strip())):
            quote = "".join(section).strip()
            yield normalize(quote), quote
            section = []
            has_body = False
        if is_heading(line):
            section.append(line)
        elif section:
            section.append(line)
            has_body = has_body or bool(line.strip())
        else:
            for sentence in statements(line):
                for fact in clauses(sentence):
                    yield normalize(fact), sentence
    if section:
        quote = "".join(section).strip()
        yield normalize(quote), quote


def assess(claim, facts):
    key = normalize(claim)
    quote = facts.get(key)
    positive = NEGATION.sub("", key)
    for fact, source in facts.items():
        if fact != key and NEGATION.sub("", fact) == positive:
            if quote:
                return {"verdict": "unsupported", "evidence": None,
                        "reason": "conflicting_policy", "related": [quote, source]}
            return {"verdict": "unsupported", "evidence": None,
                    "reason": "negation_changed", "related": [source]}
    if quote:
        return {"verdict": "supported", "evidence": quote}
    if NUMBER.search(key):
        for fact, source in facts.items():
            if NUMBER.sub("#", fact) == NUMBER.sub("#", key):
                return {"verdict": "unsupported", "evidence": None,
                        "reason": "number_changed", "related": [source]}
    return {"verdict": "unsupported", "evidence": None}


def check(reference: str, answer: str) -> list[dict]:
    """Return ordered claims with a verdict and the matching policy quote, if any."""
    if not statements(reference) or not statements(answer):
        raise ValueError("Reference and answer must both contain letters or numbers.")
    facts = dict(policy_facts(reference))
    return [{"claim": claim, **assess(claim, facts)}
            for sentence in statements(answer) for claim in clauses(sentence)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", help="Policy text")
    parser.add_argument("answer", help="Answer to check")
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.reference, args.answer), indent=2, ensure_ascii=False))
    except ValueError as error:
        parser.error(str(error))
