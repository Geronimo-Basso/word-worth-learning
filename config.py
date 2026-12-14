"""Classification thresholds for the learner advice.

Zipf frequency is log10 of occurrences per billion words.
Change the two numbers below to retune Learn / Recognise / Skip.
"""

# At or above this score the word is worth actively learning and using.
LEARN_MIN_ZIPF = 4.5

# At or above this score, and below LEARN_MIN_ZIPF, recognise it but do not
# study it for active use. Below this, including Zipf 0 (not in the list), skip.
RECOGNISE_MIN_ZIPF = 3.0

FREQUENCY_LANG = "en"
LEMMATIZER_LANG = "en"

if RECOGNISE_MIN_ZIPF > LEARN_MIN_ZIPF:
    raise ValueError("RECOGNISE_MIN_ZIPF must be less than or equal to LEARN_MIN_ZIPF")
