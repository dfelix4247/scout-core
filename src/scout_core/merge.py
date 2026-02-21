"""Lead merge/upsert behavior."""

from __future__ import annotations

from uuid import uuid4

from .identity import (
    compute_entity_key,
    normalize_domain,
    normalize_email,
    normalize_phone,
)
from .models import CanonicalLead
from .store import get_connection, get_lead_by_id, insert_or_update_lead, resolve_lead_id


def _first_non_empty(*values):
    for value in values:
        if value is None:
            continue
        if isinstance(value, str) and not value.strip():
            continue
        return value
    return None


def _union_normalized(existing: list[str], incoming: list[str], normalizer) -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()
    for value in [*existing, *incoming]:
        normalized = normalizer(value)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        ordered.append(normalized)
    return ordered


def merge_leads(existing: CanonicalLead, incoming: CanonicalLead) -> CanonicalLead:
    merged = CanonicalLead(
        lead_id=existing.lead_id,
        entity_key=existing.entity_key,
        name=_first_non_empty(existing.name, incoming.name),
        website=_first_non_empty(existing.website, incoming.website),
        domain=_first_non_empty(existing.domain, incoming.domain),
        phone_primary=_first_non_empty(existing.phone_primary, incoming.phone_primary),
        phones_all=_union_normalized(
            existing.phones_all,
            incoming.phones_all + ([incoming.phone_primary] if incoming.phone_primary else []),
            normalize_phone,
        ),
        contact_name=_first_non_empty(existing.contact_name, incoming.contact_name),
        contact_role=_first_non_empty(existing.contact_role, incoming.contact_role),
        contact_email=_first_non_empty(existing.contact_email, incoming.contact_email),
        emails_all=_union_normalized(
            existing.emails_all,
            incoming.emails_all + ([incoming.contact_email] if incoming.contact_email else []),
            normalize_email,
        ),
        address_full=_first_non_empty(existing.address_full, incoming.address_full),
        years_in_business=_first_non_empty(
            existing.years_in_business, incoming.years_in_business
        ),
        source_category=_first_non_empty(incoming.source_category, existing.source_category),
        source_url=_first_non_empty(incoming.source_url, existing.source_url),
        source_query=_first_non_empty(incoming.source_query, existing.source_query),
        provider=_first_non_empty(incoming.provider, existing.provider),
        confidence=_first_non_empty(incoming.confidence, existing.confidence),
        enriched_at=_first_non_empty(incoming.enriched_at, existing.enriched_at),
        notes=_first_non_empty(incoming.notes, existing.notes),
        extras_json={**(existing.extras_json or {}), **(incoming.extras_json or {})},
    )

    if not merged.domain:
        merged.domain = normalize_domain(merged.website)
    if not merged.phone_primary and merged.phones_all:
        merged.phone_primary = merged.phones_all[0]
    if not merged.contact_email and merged.emails_all:
        merged.contact_email = merged.emails_all[0]
    return merged


def upsert_lead(lead: CanonicalLead) -> CanonicalLead:
    entity_key = compute_entity_key(lead)

    with get_connection() as conn:
        lead_id = resolve_lead_id(conn, entity_key, str(uuid4()))
        existing = get_lead_by_id(conn, lead_id)

        lead.entity_key = entity_key
        lead.lead_id = lead_id
        lead.domain = normalize_domain(lead.domain or lead.website)
        lead.phones_all = _union_normalized(
            lead.phones_all,
            [lead.phone_primary] if lead.phone_primary else [],
            normalize_phone,
        )
        lead.emails_all = _union_normalized(
            lead.emails_all,
            [lead.contact_email] if lead.contact_email else [],
            normalize_email,
        )

        if existing:
            merged = merge_leads(existing, lead)
            return insert_or_update_lead(conn, merged)

        return insert_or_update_lead(conn, lead)
