"""Data models for canonical leads."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class CanonicalLead:
    lead_id: str | None = None
    entity_key: str | None = None
    name: str | None = None
    website: str | None = None
    domain: str | None = None
    phone_primary: str | None = None
    phones_all: list[str] = field(default_factory=list)
    contact_name: str | None = None
    contact_role: str | None = None
    contact_email: str | None = None
    emails_all: list[str] = field(default_factory=list)
    address_full: str | None = None
    years_in_business: int | None = None
    source_category: str | None = None
    source_url: str | None = None
    source_query: str | None = None
    provider: str | None = None
    confidence: float | None = None
    enriched_at: str | None = None
    notes: str | None = None
    extras_json: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
