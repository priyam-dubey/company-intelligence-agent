import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.config import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
  id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, website TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE (name, website));
CREATE TABLE IF NOT EXISTS signals (
  company_id BIGINT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
  source TEXT NOT NULL, payload JSONB NOT NULL,
  fetched_at TIMESTAMPTZ NOT NULL DEFAULT now(), UNIQUE (company_id, source));
CREATE TABLE IF NOT EXISTS verdicts (
  company_id BIGINT NOT NULL UNIQUE REFERENCES companies(id) ON DELETE CASCADE,
  fit_call TEXT NOT NULL, confidence TEXT NOT NULL, evidence JSONB NOT NULL,
  reasoning TEXT NOT NULL, follow_up_question TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
"""


def connect():
    # prepare_threshold=None keeps Supabase/Neon connection poolers happy
    return psycopg.connect(get_settings().database_url, row_factory=dict_row,
                           connect_timeout=10, prepare_threshold=None)


def init_db():
    with connect() as conn:
        conn.execute(SCHEMA)


def save_signals(name: str, website: str, signals: dict) -> int:
    with connect() as conn:
        company_id = conn.execute(
            "INSERT INTO companies (name, website) VALUES (%s, %s) "
            "ON CONFLICT (name, website) DO UPDATE SET updated_at = now() RETURNING id",
            (name, website)).fetchone()["id"]
        for source, payload in signals.items():
            conn.execute(
                "INSERT INTO signals (company_id, source, payload) VALUES (%s, %s, %s) "
                "ON CONFLICT (company_id, source) DO UPDATE "
                "SET payload = EXCLUDED.payload, fetched_at = now()",
                (company_id, source, Jsonb(payload)))
    return company_id


def save_verdict(company_id: int, v: dict):
    with connect() as conn:
        conn.execute(
            "INSERT INTO verdicts (company_id, fit_call, confidence, evidence, reasoning, "
            "follow_up_question) VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (company_id) DO UPDATE SET fit_call = EXCLUDED.fit_call, "
            "confidence = EXCLUDED.confidence, evidence = EXCLUDED.evidence, "
            "reasoning = EXCLUDED.reasoning, "
            "follow_up_question = EXCLUDED.follow_up_question, created_at = now()",
            (company_id, v["fit_call"], v["confidence"], Jsonb(v["evidence"]),
             v["reasoning"], v["follow_up_question"]))


def get_results(limit: int = 100) -> list[dict]:
    init_db()
    with connect() as conn:
        return conn.execute(
            "SELECT c.name, c.website, v.fit_call, v.confidence, v.evidence, v.reasoning, "
            "v.follow_up_question, v.created_at FROM verdicts v "
            "JOIN companies c ON c.id = v.company_id ORDER BY v.created_at DESC LIMIT %s",
            (limit,)).fetchall()
