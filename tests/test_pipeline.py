"""Pipeline checks: lemma, thresholds, and a few real wordfreq lookups."""

import pytest
from fastapi.testclient import TestClient

from app import app
from config import LEARN_MIN_ZIPF, RECOGNISE_MIN_ZIPF
from pipeline import LookupError, classify, describe_rate, lookup


def test_default_thresholds():
    assert LEARN_MIN_ZIPF == 4.5
    assert RECOGNISE_MIN_ZIPF == 3.0


@pytest.mark.parametrize(
    ("zipf", "category"),
    [
        (6.0, "Learn"),
        (4.5, "Learn"),
        (4.49, "Recognise"),
        (3.0, "Recognise"),
        (2.99, "Skip"),
        (0.0, "Skip"),
    ],
)
def test_classify_thresholds(zipf, category):
    assert classify(zipf) == category


def test_zipf_4_24_is_about_17_per_million():
    assert describe_rate(4.24) == "roughly 17 times per million words"


def test_shoes_lemma_and_higher_score():
    result = lookup("Shoes")
    assert result.original == "Shoes"
    assert result.normalized == "shoes"
    assert result.lemma == "shoe"
    assert result.zipf_surface > result.zipf_lemma
    assert result.zipf_used == result.zipf_surface
    assert result.used_form == "shoes"
    assert result.category == "Learn"
    assert "4.67" in result.why
    assert "4.24" in result.why
    assert "17" in result.why
    assert result.steps[0].title.startswith("Lowercase")
    assert result.steps[1].title == "Lemmatize"
    assert "shoe" in result.steps[1].detail


def test_house_is_learn():
    result = lookup("house")
    assert result.lemma == "house"
    assert result.category == "Learn"
    assert result.zipf_used >= 4.5


def test_perambulate_is_skip():
    result = lookup("perambulate")
    assert result.lemma == "perambulate"
    assert result.category == "Skip"
    assert result.zipf_used < 3.0


def test_running_lemmatizes_and_inadvertently_stays():
    assert lookup("running").lemma == "run"
    stayed = lookup("  Inadvertently ")
    assert stayed.normalized == "inadvertently"
    assert stayed.lemma == "inadvertently"
    assert stayed.category == "Recognise"


def test_rejects_empty_and_phrases():
    with pytest.raises(LookupError):
        lookup("   ")
    with pytest.raises(LookupError):
        lookup("ice cream")


def test_api_shoes_and_bad_input():
    client = TestClient(app)
    ok = client.post("/api/lookup", json={"word": "Shoes"})
    assert ok.status_code == 200
    body = ok.json()
    assert body["lemma"] == "shoe"
    assert body["category"] == "Learn"
    assert body["zipf_surface"] >= body["zipf_lemma"]
    assert "Wikipedia" in body["sources"]
    assert any(item["name"] == "Learn" and item["active"] for item in body["meanings"])

    bad = client.post("/api/lookup", json={"word": "   "})
    assert bad.status_code == 400

    meta = client.get("/api/meta")
    assert meta.status_code == 200
    assert meta.json()["learn_min_zipf"] == 4.5
    page = client.get("/")
    assert page.status_code == 200
    assert "Is this word worth learning?" in page.text
