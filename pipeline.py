"""Turn one typed English word into a frequency verdict.

Steps, in order:
1. Lowercase and trim.
2. Lemmatize with simplemma.
3. Score the lowercased form and the lemma with wordfreq; keep the higher Zipf.
4. Classify with the thresholds in config.py.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from simplemma import lemmatize
from wordfreq import zipf_frequency

from config import FREQUENCY_LANG, LEARN_MIN_ZIPF, LEMMATIZER_LANG, RECOGNISE_MIN_ZIPF

CATEGORIES = ("Learn", "Recognise", "Skip")

CATEGORY_MEANINGS = {
    "Learn": "Worth actively studying and using.",
    "Recognise": "Understand it when you see or hear it. No need to use it yourself.",
    "Skip": "Rare. Not worth the effort.",
}

SCALE_TEXT = (
    "The Zipf scale is the base-10 logarithm of how many times a word occurs "
    "per billion words. A score of 6 is about once per 1,000 words. A score of "
    "3 is about once per million words. Each point is a tenfold change: 5 is "
    "ten times more common than 4, and ten times rarer than 6."
)

SOURCES_TEXT = (
    "The number comes from the Python wordfreq library. For English it is one "
    "blend of Wikipedia, subtitles, news, books, web text, Reddit, and Twitter. "
    "The blend is a snapshot of usage through about 2021 and is not updated. "
    "You only get that blended number: wordfreq does not show a separate score "
    "for each source, so you cannot tell whether a word is common in books but "
    "rare in speech."
)

# Letters, with internal hyphens or apostrophes (don't, well-known). No digits.
_WORD_RE = re.compile(r"^[^\W\d_]+(?:[-'][^\W\d_]+)*$", re.UNICODE)
_EDGE_PUNCT = ".,!?;:\"“”()[]{}…/\\"
_MAX_LEN = 64


class LookupError(ValueError):
    """The input is not a single word we can check."""


@dataclass(frozen=True)
class Step:
    n: int
    title: str
    detail: str


@dataclass(frozen=True)
class Meaning:
    name: str
    text: str
    active: bool


@dataclass(frozen=True)
class WordCheck:
    original: str
    normalized: str
    lemma: str
    zipf_surface: float
    zipf_lemma: float
    zipf_used: float
    used_form: str
    category: str
    why: str
    rate_surface: str
    rate_lemma: str
    rate_used: str
    steps: tuple[Step, ...]
    scale: str
    sources: str
    meanings: tuple[Meaning, ...]
    learn_min_zipf: float
    recognise_min_zipf: float

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["steps"] = [asdict(step) for step in self.steps]
        payload["meanings"] = [asdict(item) for item in self.meanings]
        return payload


def reference() -> dict:
    """Static explanation, so the page can teach the scale before a lookup."""
    return {
        "scale": SCALE_TEXT,
        "sources": SOURCES_TEXT,
        "meanings": [
            {"name": name, "text": CATEGORY_MEANINGS[name], "active": False}
            for name in CATEGORIES
        ],
        "learn_min_zipf": LEARN_MIN_ZIPF,
        "recognise_min_zipf": RECOGNISE_MIN_ZIPF,
    }


def classify(zipf: float) -> str:
    if zipf >= LEARN_MIN_ZIPF:
        return "Learn"
    if zipf >= RECOGNISE_MIN_ZIPF:
        return "Recognise"
    return "Skip"


def describe_rate(zipf: float) -> str:
    """Plain-language frequency for a Zipf score. Zipf 0 means not in the list."""
    if zipf <= 0:
        return "no recorded occurrences in this list"
    per_million = 10 ** (zipf - 3)
    if per_million >= 10:
        return f"roughly {round(per_million):,} times per million words"
    if per_million >= 1:
        rounded = round(per_million, 1)
        if abs(rounded - 1) < 1e-9:
            return "roughly once per million words"
        text = f"{rounded:.1f}".rstrip("0").rstrip(".")
        return f"roughly {text} times per million words"
    once_per = 1_000_000 / per_million
    if once_per >= 1_000_000:
        millions = once_per / 1_000_000
        if millions >= 10:
            return f"about once per {round(millions):,} million words"
        shown = f"{millions:.1f}".rstrip("0").rstrip(".")
        if shown == "1":
            return "about once per million words"
        return f"about once per {shown} million words"
    return f"about once per {round(once_per):,} words"


def normalize(raw: str) -> str:
    text = raw.strip().lower()
    text = text.replace("’", "'").replace("‘", "'").replace("`", "'")
    text = text.strip(_EDGE_PUNCT).strip()
    text = re.sub(r"\s+", " ", text)
    return text


def _score(word: str) -> float:
    return float(zipf_frequency(word, FREQUENCY_LANG))


def _fmt_zipf(zipf: float) -> str:
    return f"{zipf:.2f}"


def _why(
    *,
    normalized: str,
    lemma: str,
    zipf_surface: float,
    zipf_lemma: float,
    zipf_used: float,
    used_form: str,
    category: str,
) -> str:
    same_form = normalized == lemma
    if same_form:
        if zipf_used <= 0:
            opening = (
                f"“{normalized}” is already a base form, and it is not in the "
                "wordfreq list, so the score is Zipf 0."
            )
        else:
            opening = (
                f"“{normalized}” is already a base form. Its Zipf score is "
                f"{_fmt_zipf(zipf_used)}, {describe_rate(zipf_used)}."
            )
    else:
        surface_bit = _form_bit(normalized, zipf_surface)
        lemma_bit = _form_bit(lemma, zipf_lemma)
        opening = (
            f"The typed form {surface_bit}. The base form {lemma_bit}. "
            "We use the higher score."
        )

    if category == "Learn":
        rule = f"at or above the {LEARN_MIN_ZIPF:.1f} learn line, so the category is Learn"
    elif category == "Recognise":
        rule = (
            f"at or above the {RECOGNISE_MIN_ZIPF:.1f} recognise line and below the "
            f"{LEARN_MIN_ZIPF:.1f} learn line, so the category is Recognise"
        )
    else:
        rule = f"below the {RECOGNISE_MIN_ZIPF:.1f} recognise line, so the category is Skip"
    if same_form:
        decision = f"The score we use is {_fmt_zipf(zipf_used)}, which is {rule}."
    else:
        decision = f"That higher score, {_fmt_zipf(zipf_used)}, is {rule}."

    other_note = ""
    if not same_form:
        other_form = lemma if used_form == normalized else normalized
        other_zipf = zipf_lemma if other_form == lemma else zipf_surface
        other_category = classify(other_zipf)
        if other_category != category:
            other_note = (
                f" On its own, “{other_form}” at {_fmt_zipf(other_zipf)} "
                f"would be {other_category}."
            )
    return f"{opening} {decision}{other_note}"


def _form_bit(form: str, zipf: float) -> str:
    if zipf <= 0:
        return f"“{form}” is not in the wordfreq list (Zipf 0)"
    return f"“{form}” is Zipf {_fmt_zipf(zipf)} ({describe_rate(zipf)})"


def lookup(raw: str) -> WordCheck:
    if not isinstance(raw, str):
        raise LookupError("Type a word.")
    original = raw.strip()
    if not original:
        raise LookupError("Type a word, then press Enter.")
    if len(original) > _MAX_LEN:
        raise LookupError("That is too long to be a single word.")

    normalized = normalize(original)
    if not normalized:
        raise LookupError("Type a word, then press Enter.")
    if " " in normalized:
        raise LookupError("Enter one word. This check does not look up phrases.")
    if not _WORD_RE.fullmatch(normalized):
        raise LookupError("Enter one English word, using letters, hyphens, or apostrophes.")

    lemma = lemmatize(normalized, lang=LEMMATIZER_LANG)
    if not lemma:
        lemma = normalized

    zipf_surface = _score(normalized)
    zipf_lemma = _score(lemma)
    if zipf_lemma > zipf_surface:
        zipf_used = zipf_lemma
        used_form = lemma
    elif zipf_surface > zipf_lemma:
        zipf_used = zipf_surface
        used_form = normalized
    else:
        zipf_used = zipf_lemma
        used_form = lemma

    category = classify(zipf_used)
    why = _why(
        normalized=normalized,
        lemma=lemma,
        zipf_surface=zipf_surface,
        zipf_lemma=zipf_lemma,
        zipf_used=zipf_used,
        used_form=used_form,
        category=category,
    )

    if normalized == lemma:
        lemma_detail = f"simplemma left “{normalized}” as a base form."
    else:
        lemma_detail = f"simplemma: “{normalized}” → “{lemma}”."

    if normalized == lemma:
        freq_detail = (
            f"wordfreq zipf_frequency(“{normalized}”, '{FREQUENCY_LANG}') "
            f"= {_fmt_zipf(zipf_surface)}. One form, so that is the score we use."
        )
    else:
        freq_detail = (
            f"wordfreq zipf_frequency for “{normalized}” is {_fmt_zipf(zipf_surface)}; "
            f"for “{lemma}” it is {_fmt_zipf(zipf_lemma)}. "
            f"The higher score is {_fmt_zipf(zipf_used)}, from “{used_form}”."
        )

    if category == "Learn":
        class_detail = (
            f"{_fmt_zipf(zipf_used)} is at or above {LEARN_MIN_ZIPF:.1f}, so Learn."
        )
    elif category == "Recognise":
        class_detail = (
            f"{_fmt_zipf(zipf_used)} is at or above {RECOGNISE_MIN_ZIPF:.1f} "
            f"and below {LEARN_MIN_ZIPF:.1f}, so Recognise."
        )
    else:
        class_detail = (
            f"{_fmt_zipf(zipf_used)} is below {RECOGNISE_MIN_ZIPF:.1f} "
            "(or the word is missing, Zipf 0), so Skip."
        )

    steps = (
        Step(1, "Lowercase and trim", f"“{original}” → “{normalized}”."),
        Step(2, "Lemmatize", lemma_detail),
        Step(3, "Look up frequency", freq_detail),
        Step(4, "Classify", class_detail),
    )
    meanings = tuple(
        Meaning(name, CATEGORY_MEANINGS[name], name == category) for name in CATEGORIES
    )
    return WordCheck(
        original=original,
        normalized=normalized,
        lemma=lemma,
        zipf_surface=round(zipf_surface, 2),
        zipf_lemma=round(zipf_lemma, 2),
        zipf_used=round(zipf_used, 2),
        used_form=used_form,
        category=category,
        why=why,
        rate_surface=describe_rate(zipf_surface),
        rate_lemma=describe_rate(zipf_lemma),
        rate_used=describe_rate(zipf_used),
        steps=steps,
        scale=SCALE_TEXT,
        sources=SOURCES_TEXT,
        meanings=meanings,
        learn_min_zipf=LEARN_MIN_ZIPF,
        recognise_min_zipf=RECOGNISE_MIN_ZIPF,
    )
