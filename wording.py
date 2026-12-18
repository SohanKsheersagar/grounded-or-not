"""Narrow English equivalences for support policies. Keep qualifiers intact."""

import re

COUNTS = "zero one two three four five six seven eight nine ten eleven twelve".split()
DURATION = re.compile(r"\b(takes?|within|after|before|for|in) (\w+) weeks?\b(?![-/])")
AUDIENCE = re.compile(r"[\w-]+(?: [\w-]+)? (?:customers|members|subscribers|users)", re.I)


def as_days(match):
    prefix, count = match.groups()
    if count in COUNTS:
        weeks = COUNTS.index(count)
    elif re.fullmatch(r"[0-9]{1,4}", count):
        weeks = int(count)
    else:
        return match.group()
    return f"{prefix} {weeks * 7} days"


def normalize(text):
    text = " ".join(text.lower().replace("’", "'").split()).rstrip(".!;")
    text = re.sub(r"^[-*•]\s+", "", text)
    text = text.replace("can't", "cannot").replace("won't", "will not")
    text = re.sub(r"\bcannot\b", "can not", text.replace("n't", " not"))
    text = re.sub(r"\bcosts nothing$", "is free", text)
    text = re.sub(r"\bcost nothing$", "are free", text)
    text = re.sub(r"([$€₹£]\d+)\.00(?![\d.,])", r"\1", text)
    return DURATION.sub(as_days, text)


# shortcut: expand explicit positive permissions for known independent actions only.
SHARED = re.compile(
    r"([\w-]+(?: [\w-]+)? can) (pause|resume|cancel|manage|edit|view) and "
    r"(pause|resume|cancel|manage|edit|view) ((?:their )?[\w-]+[.!;]?)", re.I
)
