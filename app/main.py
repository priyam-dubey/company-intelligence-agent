import logging
logger = logging.getLogger(__name__)
import secrets
import threading

from fastapi import Depends, FastAPI, Header, HTTPException

from app import db
from app.config import get_settings
from app.pipeline import run_pipeline

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="Company-Intelligence Agent")
run_lock = threading.Lock()


def require_key(x_api_key: str = Header(default="")):
    expected = get_settings().trigger_api_key
    if expected and not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Invalid X-API-Key")


@app.get("/")
def root():
    return {"service": "Company-Intelligence Agent", "docs": "/docs", "results": "/results"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/run", dependencies=[Depends(require_key)])
def run():
    if not run_lock.acquire(blocking=False):
        raise HTTPException(409, "A run is already in progress")
    try:
        return run_pipeline()
    except Exception as exc:
        logger.exception("Run failed")
        raise HTTPException(500, f"Run failed: {type(exc).__name__}") from exc
    finally:
        run_lock.release()


@app.get("/results")
def results():
    try:
        return db.get_results()
    except Exception as exc:
        logging.exception("Query failed")
        raise HTTPException(503, "Database unavailable") from exc
