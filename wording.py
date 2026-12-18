"""Narrow English equivalences for support policies. Keep qualifiers intact."""

import re

COUNTS = ("zero one two three four five six seven eight nine ten eleven twelve "
          "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty").split()
DURATION = re.compile(r"\b(takes?|within|after|before|for|in) (\w+) (weeks?)\b(?![-/])")
PRICE = re.compile(r"([$€₹£]\d+(?:,\d{3})*)\.00(?!\d|[.,]\d)")
ACTION = r"(pause|resume|cancel|manage|edit|view|delete)"
SHARED = re.compile(
    rf"([\w-]+(?: [\w-]+){{0,2}} can) {ACTION} and {ACTION} ((?:their )?[\w-]+[.!;]?)", re.I
)


def as_days(match):
    prefix, count, unit = match.groups()
    if count in COUNTS:
        weeks = COUNTS.index(count)
    elif re.fullmatch(r"[0-9]{1,4}", count):
        weeks = int(count)
    else:
        return match.group()
    if (weeks == 1) != (unit == "week"):
        return match.group()
    return f"{prefix} {weeks * 7} days"


def normalize(text):
    text = " ".join(text.lower().replace("’", "'").split()).rstrip(".!;")
    text = text.replace("can't", "cannot").replace("won't", "will not")
    text = re.sub(r"\bcannot\b", "can not", text.replace("n't", " not"))
    if not re.search(r"\b(?:no|not|never|do|does|can|may|will|must)\b", text):
        text = re.sub(r"\bcosts nothing$", "is free", text)
        text = re.sub(r"\bcost nothing$", "are free", text)
    text = PRICE.sub(r"\1", text)
    text = re.sub(r"\b(\d+) calendar days\b", r"\1 days", text)
    return DURATION.sub(as_days, text)
