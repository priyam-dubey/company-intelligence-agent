import pytest
from pydantic import ValidationError

from app import pipeline
from app.enrich import normalize_url
from app.judge import Verdict, apply_grounding

GOOD = {"fit_call": "Strong Fit", "confidence": "High", "evidence": ["[website] x"],
        "reasoning": "r", "follow_up_question": "q?"}


@pytest.mark.parametrize("raw,expected", [
    ("Example.com/", "https://example.com"),
    ("http://a.io/x/", "http://a.io/x"),
    ("", ""),
    ("not a url", ""),
    ("ftp://a.com", ""),
])
def test_normalize_url(raw, expected):
    assert normalize_url(raw) == expected


def test_schema_rejects_unknown_value():
    with pytest.raises(ValidationError):
        Verdict(**{**GOOD, "fit_call": "Maybe"})


def test_failed_scrape_forces_low_confidence():
    signals = {"website": {"ok": False, "pages": []}, "news": {"items": []}}
    verdict = apply_grounding(Verdict(**GOOD), signals)
    assert verdict.confidence == "Low"
    assert verdict.evidence == []


def test_one_failure_does_not_stop_batch(monkeypatch):
    rows = [{"Company Name": "Bad"}, {"Company Name": "Good"}]
    writes = []

    def fake_process(ws, record):
        if record["Company Name"] == "Bad":
            raise RuntimeError("boom")

    monkeypatch.setattr(pipeline.db, "init_db", lambda: None)
    monkeypatch.setattr(pipeline.sheets, "open_sheet", lambda: None)
    monkeypatch.setattr(pipeline.sheets, "read_pending", lambda ws: rows)
    monkeypatch.setattr(pipeline.sheets, "write_result",
                        lambda ws, r, u: writes.append(u["Status"]))
    monkeypatch.setattr(pipeline, "process", fake_process)
    result = pipeline.run_pipeline()
    assert result["done"] == ["Good"]
    assert writes == ["Error"]
