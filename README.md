# scout-core

`scout-core` is a lightweight Python 3.12 shared library for canonical lead identity, SQLite-backed persistence, merging, and CSV exports used by `lumen-scout` and `buyer-scout`.

## Install (editable)

```bash
cd scout-core
python -m pip install -e .
```

## Database path

`scout-core` uses SQLite as source of truth.

- Default DB path: `C:\Users\danie\dev\scout-data\scout.db`
- Override with env var: `SCOUT_DB_PATH`

The parent folder is created automatically when needed.

## Minimal usage

```python
from scout_core import CanonicalLead, export_csv, upsert_lead

lead = CanonicalLead(
    name="Acme Roofing",
    website="https://acmeroofing.example.com",
    phone_primary="(555) 123-4567",
    contact_email="Owner@AcmeRoofing.Example.com",
    source_category="manual",
    provider="manual",
    confidence=0.9,
    extras_json={"city": "Denver", "segment": "roofing"},
)

saved = upsert_lead(lead)
print(saved.lead_id, saved.entity_key)

buyers_csv = export_csv("buyers", "./out/buyers.csv")
schools_csv = export_csv("schools", "./out/schools.csv")
print(buyers_csv, schools_csv)
```
