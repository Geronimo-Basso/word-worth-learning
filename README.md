# Is this word worth learning?

A small local page for an advanced (C1/C2) English learner. Type one English word, press Enter, and the page says whether that word is common enough to **Learn**, only common enough to **Recognise**, or rare enough to **Skip**.

The check is deliberately simple, and every step is shown on the page:

1. Lowercase and trim the word.
2. Lemmatize it with [simplemma](https://github.com/adbar/simplemma) (`shoes` → `shoe`, `running` → `run`). A form such as `inadvertently` stays `inadvertently`.
3. Look up Zipf frequency with [wordfreq](https://github.com/rspeer/wordfreq): `zipf_frequency(word, "en")`. Score the lowercased form and the lemma, and use the higher score. Both scores are shown.

## Categories

Thresholds live in one place, [`config.py`](config.py):

| Zipf score | Category | What it means |
| --- | --- | --- |
| 4.5 or above | Learn | Worth actively studying and using. |
| 3.0 up to, but not including, 4.5 | Recognise | Understand it when you see or hear it. No need to use it yourself. |
| Below 3.0, or missing from wordfreq (Zipf 0) | Skip | Rare. Not worth the effort. |

Zipf frequency is the base-10 log of occurrences per billion words. 6 is about once per 1,000 words. 3 is about once per million. Each point is a tenfold change.

wordfreq’s English number is one blend of Wikipedia, subtitles, news, books, web text, Reddit, and Twitter. The data is a snapshot of usage through about 2021. There is no per-source breakdown.

simplemma is enough for this version: it removes regular plurals and `-ing` forms, and it leaves adverbs such as `inadvertently` alone, without a spaCy model download. It can still pick a surprising base form (`better` → `good`, `leaves` → `leave`). That choice is printed in the steps.

## Run on a Mac

You need Python 3.10 or newer. From this directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

Leave that terminal running. Type a word in the box and press Enter.

## Tests

With the same virtual environment active:

```bash
python -m pytest
```

The tests cover `shoes` → `shoe`, `house` as Learn, `perambulate` as Skip, and the threshold boundaries.

## Next steps (not in v1)

- Oxford 3000 and Oxford 5000 membership, which answers a different question from raw frequency: is this word on a learner list?
- Dictionary register labels (formal, literary, technical, slang), so a frequent word in the wrong register is not blindly marked Learn.
- A separate SUBTLEX score, so spoken and subtitle frequency can be seen on its own. Subtitles are already inside the wordfreq blend, but the blend does not show that slice.
