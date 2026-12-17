from __future__ import annotations

import argparse
import csv
import sys

from .core import dedupe


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="crm-dedupe", description="Merge duplicate contacts in a CSV export.")
    p.add_argument("input")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--report", help="write a CSV listing each duplicate group")
    p.add_argument("--email-col", default="email")
    p.add_argument("--phone-col", default="phone")
    p.add_argument("--name-col", default="name")
    p.add_argument("--company-col", default="company")
    p.add_argument("--country", default="", help="default country calling code, e.g. 880 or 1")
    p.add_argument("--threshold", type=float, default=0.92)
    a = p.parse_args(argv)

    with open(a.input, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = list(reader)

    out, clusters = dedupe(rows, email_col=a.email_col, phone_col=a.phone_col,
                           name_col=a.name_col if a.name_col in fields else None,
                           company_col=a.company_col if a.company_col in fields else None,
                           name_threshold=a.threshold, default_country=a.country)

    with open(a.output, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out)

    if a.report:
        with open(a.report, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["group", "row_number", *fields])
            for g, cluster in enumerate(clusters, 1):
                for i in cluster:
                    w.writerow([g, i + 2, *[rows[i].get(c, "") for c in fields]])

    removed = len(rows) - len(out)
    print(f"{len(rows)} rows -> {len(out)} rows ({removed} duplicates merged in {len(clusters)} groups)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
