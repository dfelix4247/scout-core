"""CSV exports for scout-core lead views."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import CanonicalLead
from .store import fetch_all_leads, get_connection

BUYERS_COLUMNS = [
    "lead_id",
    "business_name",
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
    "enriched_at",
    "confidence",
    "notes",
]

SCHOOLS_BASE_COLUMNS = [
    "lead_id",
    "name",
    "city",
    "website",
    "domain",
    "contact_name",
    "contact_email",
    "phone_primary",
    "address_full",
    "source_category",
    "provider",
    "enriched_at",
    "notes",
]


def _lead_to_buyers_row(lead: CanonicalLead) -> dict[str, str | int | float | None]:
    return {
        "lead_id": lead.lead_id,
        "business_name": lead.name,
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
        "enriched_at": lead.enriched_at,
        "confidence": lead.confidence,
        "notes": lead.notes,
    }


def _lead_to_schools_row(
    lead: CanonicalLead, extra_columns: list[str]
) -> dict[str, str | int | float | None]:
    row = {
        "lead_id": lead.lead_id,
        "name": lead.name,
        "city": (lead.extras_json or {}).get("city"),
        "website": lead.website,
        "domain": lead.domain,
        "contact_name": lead.contact_name,
        "contact_email": lead.contact_email,
        "phone_primary": lead.phone_primary,
        "address_full": lead.address_full,
        "source_category": lead.source_category,
        "provider": lead.provider,
        "enriched_at": lead.enriched_at,
        "notes": lead.notes,
    }
    for key in extra_columns:
        row[key] = (lead.extras_json or {}).get(key)
    return row


def export_csv(view_name: str, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with get_connection() as conn:
        leads = fetch_all_leads(conn)

    if view_name == "buyers":
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=BUYERS_COLUMNS)
            writer.writeheader()
            for lead in leads:
                writer.writerow(_lead_to_buyers_row(lead))
        return path

    if view_name == "schools":
        extra_keys: set[str] = set()
        for lead in leads:
            extra_keys.update((lead.extras_json or {}).keys())
        extra_columns = sorted(extra_keys - set(SCHOOLS_BASE_COLUMNS))
        columns = [*SCHOOLS_BASE_COLUMNS, *extra_columns]

        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            for lead in leads:
                writer.writerow(_lead_to_schools_row(lead, extra_columns))
        return path

    raise ValueError("view_name must be one of: buyers, schools")
