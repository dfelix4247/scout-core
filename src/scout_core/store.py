"""SQLite access layer for scout-core."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .config import get_db_path
from .models import CanonicalLead


LEAD_COLUMNS = [
    "lead_id",
    "entity_key",
    "name",
    "website",
    "domain",
    "phone_primary",
    "phones_all",
    "contact_name",
    "contact_role",
    "contact_email",
    "emails_all",
    "address_full",
    "years_in_business",
    "source_category",
    "source_url",
    "source_query",
    "provider",
    "confidence",
    "enriched_at",
    "notes",
    "extras_json",
    "updated_at",
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _deserialize_lead(row: sqlite3.Row) -> CanonicalLead:
    return CanonicalLead(
        lead_id=row["lead_id"],
        entity_key=row["entity_key"],
        name=row["name"],
        website=row["website"],
        domain=row["domain"],
        phone_primary=row["phone_primary"],
        phones_all=json.loads(row["phones_all"] or "[]"),
        contact_name=row["contact_name"],
        contact_role=row["contact_role"],
        contact_email=row["contact_email"],
        emails_all=json.loads(row["emails_all"] or "[]"),
        address_full=row["address_full"],
        years_in_business=row["years_in_business"],
        source_category=row["source_category"],
        source_url=row["source_url"],
        source_query=row["source_query"],
        provider=row["provider"],
        confidence=row["confidence"],
        enriched_at=row["enriched_at"],
        notes=row["notes"],
        extras_json=json.loads(row["extras_json"] or "{}"),
    )


def _serialize_lead(lead: CanonicalLead) -> dict[str, object]:
    return {
        "lead_id": lead.lead_id,
        "entity_key": lead.entity_key,
        "name": lead.name,
        "website": lead.website,
        "domain": lead.domain,
        "phone_primary": lead.phone_primary,
        "phones_all": json.dumps(lead.phones_all or []),
        "contact_name": lead.contact_name,
        "contact_role": lead.contact_role,
        "contact_email": lead.contact_email,
        "emails_all": json.dumps(lead.emails_all or []),
        "address_full": lead.address_full,
        "years_in_business": lead.years_in_business,
        "source_category": lead.source_category,
        "source_url": lead.source_url,
        "source_query": lead.source_query,
        "provider": lead.provider,
        "confidence": lead.confidence,
        "enriched_at": lead.enriched_at,
        "notes": lead.notes,
        "extras_json": json.dumps(lead.extras_json or {}),
        "updated_at": utc_now_iso(),
    }


def _build_connection(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_db_path()
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def get_connection(db_path: Path | None = None):
    conn = _build_connection(db_path)
    try:
        ensure_schema(conn)
        yield conn
        conn.commit()
    finally:
        conn.close()


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS lead_identity (
            entity_key TEXT PRIMARY KEY,
            lead_id TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS leads (
            lead_id TEXT PRIMARY KEY,
            entity_key TEXT NOT NULL,
            name TEXT,
            website TEXT,
            domain TEXT,
            phone_primary TEXT,
            phones_all TEXT,
            contact_name TEXT,
            contact_role TEXT,
            contact_email TEXT,
            emails_all TEXT,
            address_full TEXT,
            years_in_business INTEGER,
            source_category TEXT,
            source_url TEXT,
            source_query TEXT,
            provider TEXT,
            confidence REAL,
            enriched_at TEXT,
            notes TEXT,
            extras_json TEXT,
            updated_at TEXT NOT NULL
        )
        """
    )


def get_lead_by_id(conn: sqlite3.Connection, lead_id: str) -> CanonicalLead | None:
    row = conn.execute("SELECT * FROM leads WHERE lead_id = ?", (lead_id,)).fetchone()
    if not row:
        return None
    return _deserialize_lead(row)


def insert_or_update_lead(conn: sqlite3.Connection, lead: CanonicalLead) -> CanonicalLead:
    payload = _serialize_lead(lead)
    placeholders = ", ".join(f":{column}" for column in LEAD_COLUMNS)
    conn.execute(
        f"""
        INSERT INTO leads ({', '.join(LEAD_COLUMNS)})
        VALUES ({placeholders})
        ON CONFLICT(lead_id) DO UPDATE SET
            entity_key=excluded.entity_key,
            name=excluded.name,
            website=excluded.website,
            domain=excluded.domain,
            phone_primary=excluded.phone_primary,
            phones_all=excluded.phones_all,
            contact_name=excluded.contact_name,
            contact_role=excluded.contact_role,
            contact_email=excluded.contact_email,
            emails_all=excluded.emails_all,
            address_full=excluded.address_full,
            years_in_business=excluded.years_in_business,
            source_category=excluded.source_category,
            source_url=excluded.source_url,
            source_query=excluded.source_query,
            provider=excluded.provider,
            confidence=excluded.confidence,
            enriched_at=excluded.enriched_at,
            notes=excluded.notes,
            extras_json=excluded.extras_json,
            updated_at=excluded.updated_at
        """,
        payload,
    )
    saved = get_lead_by_id(conn, lead.lead_id or "")
    if not saved:
        raise RuntimeError("Failed to save lead")
    return saved


def resolve_lead_id(conn: sqlite3.Connection, entity_key: str, new_lead_id: str) -> str:
    row = conn.execute(
        "SELECT lead_id FROM lead_identity WHERE entity_key = ?", (entity_key,)
    ).fetchone()
    if row:
        return str(row["lead_id"])
    conn.execute(
        "INSERT INTO lead_identity (entity_key, lead_id) VALUES (?, ?)",
        (entity_key, new_lead_id),
    )
    return new_lead_id


def fetch_all_leads(conn: sqlite3.Connection) -> list[CanonicalLead]:
    rows = conn.execute("SELECT * FROM leads ORDER BY updated_at DESC").fetchall()
    return [_deserialize_lead(row) for row in rows]
