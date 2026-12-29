import logging
from datetime import datetime, timezone

from app import db, sheets
from app.config import get_settings
from app.enrich import enrich, normalize_url
from app.judge import judge

log = logging.getLogger("pipeline")


def process(ws, record: dict):
    name = record["Company Name"]
    website = normalize_url(record["Website"]) or record["Website"].lower()
    signals = enrich(name, record["Website"])
    company_id = db.save_signals(name, website, signals)
    verdict = judge(name, signals).model_dump()
    db.save_verdict(company_id, verdict)
    sheets.write_result(ws, record, {
        "Status": "Done",
        "Fit Call": verdict["fit_call"],
        "Confidence": verdict["confidence"],
        "Evidence": "\n".join(verdict["evidence"]),
        "Follow-up Question": verdict["follow_up_question"],
        "Reasoning": verdict["reasoning"],
        "Last Updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })


def run_pipeline() -> dict:
    db.init_db()
    ws = sheets.open_sheet()
    pending = sheets.read_pending(ws)
    batch = pending[:get_settings().batch_limit]
    done, failed = [], []
    for record in batch:
        name = record["Company Name"]
        try:
            process(ws, record)
            done.append(name)
        except Exception as exc:
            log.exception("Failed: %s", name)
            failed.append({"company": name, "error": type(exc).__name__})
            try:
                sheets.write_result(ws, record, {
                    "Status": "Error",
                    "Reasoning": f"Run failed ({type(exc).__name__}). Set Status to Pending to retry.",
                    "Last Updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                })
            except Exception:
                log.exception("Could not mark Error: %s", name)
    return {"done": done, "failed": failed, "remaining": len(pending) - len(batch)}
