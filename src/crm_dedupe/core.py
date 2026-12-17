from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

GMAIL_DOMAINS = {"gmail.com", "googlemail.com"}


def normalize_email(value: str | None, gmail_rules: bool = True) -> str:
    v = (value or "").strip().lower()
    if "@" not in v:
        return ""
    local, _, domain = v.rpartition("@")
    if gmail_rules and domain in GMAIL_DOMAINS:
        local = local.split("+", 1)[0].replace(".", "")
        domain = "gmail.com"
    return f"{local}@{domain}"


def normalize_phone(value: str | None, default_country: str = "") -> str:
    digits = re.sub(r"\D", "", value or "")
    if not digits:
        return ""
    if digits.startswith("00"):
        digits = digits[2:]
    elif default_country and digits.startswith("0"):
        digits = default_country + digits[1:]
    return digits if len(digits) >= 7 else ""


def normalize_name(value: str | None) -> str:
    v = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    return " ".join(sorted(re.sub(r"[^a-z ]", " ", v.lower()).split()))


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def find_clusters(rows: list[dict], email_col: str = "email", phone_col: str = "phone",
                  name_col: str | None = "name", company_col: str | None = "company",
                  name_threshold: float = 0.92, default_country: str = "") -> list[list[int]]:
    """Group row indices that refer to the same person."""
    uf = _UnionFind(len(rows))
    seen: dict[str, int] = {}
    for i, r in enumerate(rows):
        keys = []
        e = normalize_email(r.get(email_col))
        p = normalize_phone(r.get(phone_col), default_country)
        if e:
            keys.append("e:" + e)
        if p:
            keys.append("p:" + p[-10:])  # compare last 10 digits to ignore country-code differences
        for k in keys:
            if k in seen:
                uf.union(seen[k], i)
            else:
                seen[k] = i

    if name_col:
        # fuzzy names, only within the same company (or both blank) to avoid false merges
        buckets: dict[str, list[int]] = {}
        for i, r in enumerate(rows):
            n = normalize_name(r.get(name_col))
            if n:
                comp = (r.get(company_col) or "").strip().lower() if company_col else ""
                buckets.setdefault(comp, []).append(i)
        for comp, idxs in buckets.items():
            if not comp:
                continue
            names = [(i, normalize_name(rows[i].get(name_col))) for i in idxs]
            for a in range(len(names)):
                for b in range(a + 1, len(names)):
                    if SequenceMatcher(None, names[a][1], names[b][1]).ratio() >= name_threshold:
                        uf.union(names[a][0], names[b][0])

    groups: dict[int, list[int]] = {}
    for i in range(len(rows)):
        groups.setdefault(uf.find(i), []).append(i)
    return [g for g in groups.values() if len(g) > 1]


def merge_rows(rows: list[dict]) -> dict:
    """Keep the most complete row as the base and fill its blanks from the others."""
    ranked = sorted(rows, key=lambda r: sum(1 for v in r.values() if str(v or "").strip()), reverse=True)
    merged = dict(ranked[0])
    for r in ranked[1:]:
        for k, v in r.items():
            if not str(merged.get(k) or "").strip() and str(v or "").strip():
                merged[k] = v
    return merged


def dedupe(rows: list[dict], **kwargs) -> tuple[list[dict], list[list[int]]]:
    clusters = find_clusters(rows, **kwargs)
    in_cluster = {i for c in clusters for i in c}
    out: list[dict] = []
    first_of = {min(c): c for c in clusters}
    for i, r in enumerate(rows):
        if i in first_of:
            out.append(merge_rows([rows[j] for j in first_of[i]]))
        elif i not in in_cluster:
            out.append(r)
    return out, clusters
