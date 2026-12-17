# crm-csv-dedupe

[![CI](https://github.com/rahmatanik/crm-csv-dedupe/actions/workflows/ci.yml/badge.svg)](https://github.com/rahmatanik/crm-csv-dedupe/actions/workflows/ci.yml) ![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white) ![Stdlib only](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen) ![License](https://img.shields.io/badge/license-MIT-blue)

Clean up contact exports from GoHighLevel, HubSpot, Systeme.io, WooCommerce customers, Knack or any CRM
**before** re-importing them. Finds duplicates that simple "exact email" matching misses and merges them
into the most complete record.

## How matching works

| Signal | Normalization |
|---|---|
| Email | trimmed, lower-cased; Gmail dots and `+tags` removed |
| Phone | digits only, `00` prefix stripped, optional default country code, last 10 digits compared |
| Name | accents removed, token-sorted (`Doe Jane` = `Jane Doe`), fuzzy ratio ≥ threshold **within the same company** |

Matches are chained with union-find, so *A shares an email with B* and *B shares a phone with C*
puts A, B and C in one group. Each group is merged by keeping the row with the most filled fields and
filling its blanks from the others.

## CLI

```bash
pip install crm-csv-dedupe
crm-dedupe contacts.csv -o clean.csv --report duplicates.csv --country 880
# 12,480 rows -> 11,902 rows (578 duplicates merged in 431 groups)
```

Column names are configurable: `--email-col`, `--phone-col`, `--name-col`, `--company-col`.
The report lists every group with original row numbers so you can review merges before importing.

## Library

```python
from crm_dedupe import dedupe
clean_rows, groups = dedupe(rows, default_country="1", name_threshold=0.9)
```

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
```

## License

MIT © Rahmat Ullah
