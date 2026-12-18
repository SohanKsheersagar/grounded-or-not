"""Optional local inference. Never download a model during a check."""

import json
import math
import re
from functools import lru_cache
from pathlib import Path

from parsing import SCOPE
from wording import normalize

MODEL_DIR = Path(__file__).resolve().parent / ".nli"
# Selected on the development examples. This score is not a probability of correctness.
THRESHOLD = 0.98
# Keep high-risk qualifiers and quantities out of automatic paraphrase approval.
RESTRICTED = re.compile(
    r"\d|[$₹€£%?;:\n]|\b(?:no|not|never|none|without|but|and|or|except\w*|"
    r"exclud\w*|members?|unopened|unused|sealed|subject|must|may|always|"
    r"required|unless|approval|before|after|within|during|over|under|"
    r"all|every|any|anytime|unlimited|daily|hourly|weekly|monthly|yearly|"
    r"around the clock|nonstop|continuous(?:ly)?|instant(?:ly)?|immediate(?:ly)?|"
    r"days?|weeks?|months?|hours?|fees? apply|terms?|restrictions?)\b"
)


def eligible(text):
    key = normalize(text)
    return "\n" not in text and not (SCOPE.search(key) or RESTRICTED.search(key))


def single_substitution(premise, claim):
    # One changed word can replace the entire action, even with a high NLI score.
    left, right = normalize(premise).split(), normalize(claim).split()
    return len(left) == len(right) and sum(a != b for a, b in zip(left, right)) == 1


@lru_cache(maxsize=1)
def load_predictor():
    """Load the local MiniLM NLI export once per process."""
    files = [MODEL_DIR / name for name in ("config.json", "tokenizer.json", "onnx/model.onnx")]
    if not all(path.is_file() for path in files):
        raise RuntimeError("Missing local NLI files in .nli/. See README for the one-time setup.")
    try:
        import onnxruntime as ort
        import numpy as np
        from tokenizers import Tokenizer
    except ImportError as exc:
        raise RuntimeError("Install requirements-semantic.txt for --semantic.") from exc
    try:
        ort.disable_telemetry_events()
        config = json.loads(files[0].read_text(encoding="utf-8"))
        labels = [config["id2label"][str(i)].lower() for i in range(3)]
        if set(labels) != {"entailment", "neutral", "contradiction"}:
            raise ValueError("Expected three NLI labels")
        tokenizer = Tokenizer.from_file(str(files[1]))
        tokenizer.no_truncation()
        tokenizer.no_padding()
        session = ort.InferenceSession(str(files[2]), providers=["CPUExecutionProvider"])
    except Exception as exc:
        raise RuntimeError(f"Cannot load local NLI model: {exc}") from exc

    def predict(premise, hypothesis):
        pair = tokenizer.encode(premise, hypothesis)
        # Truncating a passage could remove a qualification.
        if len(pair.ids) > 512:
            return None
        values = {"input_ids": pair.ids, "attention_mask": pair.attention_mask,
                  "token_type_ids": pair.type_ids}
        feeds = {item.name: np.asarray([values[item.name]], dtype=np.int64)
                 for item in session.get_inputs()}
        logits = session.run(None, feeds)[0][0]
        weights = np.exp(logits - logits.max())
        return dict(zip(labels, (weights / weights.sum()).tolist()))

    return predict


def review(evidence, rows):
    """Only revisit unresolved claims. Contradictory or incomplete evidence vetoes approval."""
    predict = load_predictor()
    passages = list(dict.fromkeys(source for source in evidence if eligible(source)))
    for row in rows:
        claim = row["claim"]
        if row["verdict"] != "unsupported" or "reason" in row or not eligible(claim):
            continue
        best = None
        for passage in passages:
            if single_substitution(passage, claim):
                continue
            scores = predict(passage, claim)
            if not scores or not all(map(math.isfinite, scores.values())):
                break
            if scores["contradiction"] >= 0.5:
                break
            score = scores["entailment"]
            if score >= THRESHOLD and (best is None or score > best[0]):
                best = score, passage
        else:
            if best:
                row.update(verdict="supported", evidence=best[1],
                           method="nli", entailment_score=round(best[0], 4))
    return rows
