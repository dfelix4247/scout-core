"""Lead identity and deterministic entity-key utilities."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import urlparse

from .models import CanonicalLead


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    collapsed = re.sub(r"\s+", " ", value.strip().lower())
    return collapsed


def normalize_domain(value: str | None) -> str:
    if not value:
        return ""
    raw = value.strip().lower()
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    host = parsed.netloc or parsed.path
    host = host.strip().lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def normalize_phone(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\D", "", value)


def normalize_email(value: str | None) -> str:
    if not value:
        return ""
    return value.strip().lower()


def normalize_address(value: str | None) -> str:
    return normalize_text(value)


def compute_entity_key(lead: CanonicalLead) -> str:
    domain = normalize_domain(lead.domain or lead.website)
    if domain:
        return domain

    name = normalize_text(lead.name)
    phone = normalize_phone(lead.phone_primary)
    if name and phone:
        return f"{name}|{phone}"

    address = normalize_address(lead.address_full)
    if name and address:
        return f"{name}|{address}"

    if name:
        return name

    fallback_payload = "|".join(
        [
            normalize_phone(lead.phone_primary),
            normalize_email(lead.contact_email),
            normalize_address(lead.address_full),
            normalize_domain(lead.website),
            normalize_text(lead.source_url),
            normalize_text(lead.source_query),
        ]
    )
    digest = hashlib.sha256(fallback_payload.encode("utf-8")).hexdigest()
    return f"anon:{digest[:24]}"
