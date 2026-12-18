"""Check short English support answers against a policy, one claim at a time."""

import argparse
import json
import re

from wording import AUDIENCE, SHARED, normalize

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
PLAN = re.compile(r"\b(?:plan|tier|level) \d+\b")
CONTINUATION = re.compile(r"^(?:for|if|unless|except|only|when)\b", re.I)
NEGATION = re.compile(r"\bnot\b\s*")


def statements(text):
    parts = [part.strip() for part in BOUNDARY.split(text.strip())]
    return [part for part in parts if any(c.isalnum() for c in part)]


def clauses(sentence):
    # shortcut: keep potentially scoped clauses together until we have a syntax parser.
    parts = JOIN.split(sentence)
    if SCOPE.search(sentence):
        return [sentence]
    shared = SHARED.fullmatch(sentence)
    if shared:
        subject, first, second, obj = shared.groups()
        return [f"{subject} {action} {obj}" for action in (first, second)]
    # A verb at the start of the second part likely shares the first subject.
    for part in parts:
        verb = VERB.search(normalize(part))
        if not verb or verb.start() == 0:
            return [sentence]
    return parts


def is_heading(line):
    line = line.strip()
    return (AUDIENCE.fullmatch(line) or line.endswith((":", ",")) or line.startswith("#")
            or bool(re.match(r"^for\b.*\bonly[.!]?$", line, re.I)))


def section_fact(lines):
    quote = "".join(lines).strip()
    if AUDIENCE.fullmatch(lines[0].strip()):
        return normalize(lines[0].strip() + ": " + "".join(lines[1:])), quote
    return normalize(quote), quote


def policy_facts(reference):
    # A heading scopes the following paragraph, even across a blank separator.
    section = []
    has_body = False
    lines = reference.splitlines(keepends=True)
    for i, line in enumerate(lines):
        following = lines[i + 1].strip() if i + 1 < len(lines) else ""
        unfinished = line.strip() and not line.strip().endswith((".", "!", ";", "?"))
        if not section and unfinished and CONTINUATION.match(following):
            section.append(line)
            continue
        if section and has_body and (is_heading(line) or not line.strip()):
            yield section_fact(section)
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
        yield section_fact(section)


def assess(claim, facts):
    key = normalize(claim)
    quote = facts.get(key)
    for fact, source in facts.items():
        if fact == key:
            continue
        if NEGATION.sub("", fact) == NEGATION.sub("", key):
            reason = "negation_changed"
        elif (NUMBER.search(key) and NUMBER.split(fact) == NUMBER.split(key)
              and PLAN.findall(fact) == PLAN.findall(key)):
            reason = "number_changed"
        else:
            continue

        return {"verdict": "unsupported", "evidence": None,
                "reason": "conflicting_policy" if quote else reason,
                "related": [quote, source] if quote else [source]}
    if quote:
        return {"verdict": "supported", "evidence": quote}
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
