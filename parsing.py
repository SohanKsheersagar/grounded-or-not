"""Read document structure before deriving claims. Keep quotes separate from keys."""

import re

from wording import SHARED, normalize

MARKER = re.compile(r"^(?:[-*•]|\d+[.)])\s+")
RULE = re.compile(r"(?:-{3,}|\*{3,}|_{3,})")
TITLE = re.compile(
    r"(?:for )?(?:[\w-]+ ){0,3}(?:customers|members|subscribers|users|tiers?|plans?)"
    r"(?: only)?[.!]?", re.I
)
BREAK = re.compile(r"(?<=[.!?;])\s+")
ABBREV = re.compile(r"\b(?:e\.g|i\.e|dr|mr|mrs|ms|sec|prof|vs)\.$", re.I)
JOIN = re.compile(r",?\s+(?:and|but)\s+", re.I)
SCOPE = re.compile(
    r"\b(?:if|unless|except|only|when|provided|until|while|excluding|without|subject to|"
    r"neither|either|for(?! \d+ days?\b)|on|in)\b|:"
)
# shortcut: only separate familiar, complete assertions. Unknown tails may
# qualify the first clause, so keep them attached until a parser can resolve them.
ASSERTION = re.compile(
    r"(?:[\w'-]+ ){1,5}(?:"
    r"(?:is|are) (?:not )?(?:free|refundable|available|included|eligible|allowed)|"
    r"(?:costs?|takes?|lasts?) (?:[$€₹£]?\d[\d.,%]*)(?: \w+)?|"
    r"(?:do not |does not )?(?:earns?|receives?|ships?|expires?|arrives?) .+|"
    r"(?:can|may|must|will) (?:not )?(?:pause|resume|return|cancel|receive|earn|"
    r"exchange|request|use|pay|ship|track|edit|view|delete)\b.*)"
)
DEPENDENT = re.compile(r"^(?:this|that|it|these|those|they)\b")


def independent(text):
    key = normalize(text)
    return ASSERTION.fullmatch(key) and not (SCOPE.search(key) or DEPENDENT.search(key))


def clauses(sentence):
    key = normalize(sentence)
    if SCOPE.search(key) or sentence.endswith("?"):
        return [sentence]
    shared = SHARED.fullmatch(sentence)
    if shared:
        subject, first, second, obj = shared.groups()
        return [f"{subject} {action} {obj}" for action in (first, second)]
    parts = JOIN.split(sentence)
    if len(parts) > 1 and all(independent(part) for part in parts):
        return parts
    return [sentence]


def sentences(line):
    start = 0
    for boundary in BREAK.finditer(line):
        stop = boundary.start()
        if ABBREV.search(line, max(start, stop - 12), stop):
            continue
        yield line[start:stop]
        start = boundary.end()
    yield line[start:]


def heading(line):
    audience = TITLE.fullmatch(line) and not independent(line)
    if line.startswith("#") or line.endswith(":") or audience:
        return line.lstrip("# ").rstrip(":.!")
    return None


def logical_lines(text):
    """Keep unfinished statements together across soft wraps and blank lines."""
    pending = None
    offset = 0
    previous = ""
    for raw in text.splitlines(keepends=True):
        start = offset
        offset += len(raw)
        line = raw.strip()
        if not line:
            continue

        if pending is not None:
            structural = MARKER.match(line) or RULE.fullmatch(line)
            wrapped = previous.endswith(",") or SCOPE.match(normalize(line))
            new_statement = independent(previous) and (heading(line) or independent(line))
            if structural or (not wrapped and new_statement):
                yield pending, start
                pending = None

        if pending is None:
            if RULE.fullmatch(line) or heading(line):
                yield start, offset
                continue
            pending = start
        if line.endswith((".", "!", ";", "?")) and not ABBREV.search(line):
            yield pending, offset
            pending = None
        previous = line
    if pending is not None:
        yield pending, len(text)


def claims(text):
    """Keep heading scope until a new section or the end of its first paragraph."""
    title = None
    body_end = None
    for start, end in logical_lines(text):
        raw = text[start:end].strip()
        if body_end is not None and text[body_end:start].count("\n") > 1:
            title = None
        if RULE.fullmatch(raw):
            title = None
            continue
        label = heading(raw) if len(raw.splitlines()) == 1 else None
        if label:
            title, title_start = label, start
            body_end = None
            continue

        body_end = start + len(text[start:end].rstrip())
        body = MARKER.sub("", raw)
        for sentence in sentences(body):
            if not any(c.isalnum() for c in sentence):
                continue
            if title:
                yield f"{title}: {sentence}", text[title_start:end].strip()
            else:
                for part in clauses(sentence):
                    yield part, sentence
