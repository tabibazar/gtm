#!/usr/bin/env python3
"""Stage 2: data cleaning. Pure local logic, no vendors.

Usage: python3 scripts/clean.py <input.csv> [--check-network]

Reads a raw-stage CSV, writes a clean-stage CSV to data/01-clean/ with a
timestamped name (never overwrites anything), and prints a before/after
report with a breakdown of every dropped row.

Steps:
  1. Validate input against the raw schema (delegated to validate.py logic).
  2. Normalize domains: lowercase, strip scheme, www., path, port.
  3. Drop rows missing required fields (company_name, domain).
  4. Drop rows whose domain is not a plausible hostname.
  5. Drop parked-looking domains by keyword. With --check-network, also
     drop domains that fail DNS resolution (dead) and fetch the homepage
     to catch parking pages by their markers.
  6. Dedupe on normalized domain, keeping the first occurrence.
  7. Normalize company names: strip legal suffixes, collapse whitespace.

--check-network requires outbound DNS/HTTP. Leave it off for fixtures and
offline runs; the report notes whether the check ran.
"""

import csv
import re
import socket
import subprocess
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from schema import CLEAN

OUT_DIR = REPO_ROOT / "data" / "01-clean"

DOMAIN_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")

PARKED_DOMAIN_KEYWORDS = [
    "for-sale", "forsale", "domainsale", "buythisdomain", "parked", "parking",
]
PARKED_PAGE_MARKERS = [
    "this domain is for sale", "buy this domain", "domain parking",
    "sedoparking", "parkingcrew", "godaddy.com/domainsearch",
]

LEGAL_SUFFIXES = [
    "incorporated", "corporation", "limited", "company",
    "inc", "llc", "l.l.c", "ltd", "gmbh", "corp", "plc", "pty", "sarl", "co",
]
SUFFIX_RE = re.compile(
    r"[\s,.]+(?:" + "|".join(re.escape(s) for s in LEGAL_SUFFIXES) + r")\.?$",
    re.IGNORECASE,
)


def normalize_domain(raw):
    d = raw.strip().lower()
    d = re.sub(r"^[a-z]+://", "", d)
    d = d.split("/")[0].split("?")[0].split(":")[0]
    if d.startswith("www."):
        d = d[4:]
    return d


def normalize_company_name(raw):
    name = re.sub(r"\s+", " ", raw.strip())
    stripped = SUFFIX_RE.sub("", name).strip(" ,.")
    return (stripped or name).lower()


def domain_resolves(domain):
    try:
        socket.getaddrinfo(domain, 443, proto=socket.IPPROTO_TCP)
        return True
    except OSError:
        return False


def looks_parked_online(domain):
    try:
        req = urllib.request.Request(f"https://{domain}", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read(65536).decode("utf-8", errors="replace").lower()
        return any(marker in body for marker in PARKED_PAGE_MARKERS)
    except Exception:
        return False  # unreachable is handled by the DNS check, not here


def validate_input(path):
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "validate.py"), "raw", str(path)],
        capture_output=True, text=True,
    )
    print(result.stdout, end="")
    if result.returncode != 0:
        print(result.stderr, end="")
        print("Input failed raw-schema validation. Not cleaning anything.")
        sys.exit(1)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check_network = "--check-network" in sys.argv
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)

    in_path = Path(args[0])
    validate_input(in_path)

    with open(in_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    before = len(rows)

    dropped = Counter()
    dropped_rows = []
    seen_domains = set()
    kept = []

    for row in rows:
        company = (row.get("company_name") or "").strip()
        domain_raw = (row.get("domain") or "").strip()

        if not company or not domain_raw:
            dropped["missing_required_field"] += 1
            dropped_rows.append((row, "missing_required_field"))
            continue

        domain = normalize_domain(domain_raw)
        if not DOMAIN_RE.match(domain):
            dropped["invalid_domain"] += 1
            dropped_rows.append((row, "invalid_domain"))
            continue

        if any(k in domain for k in PARKED_DOMAIN_KEYWORDS):
            dropped["parked_domain_keyword"] += 1
            dropped_rows.append((row, "parked_domain_keyword"))
            continue

        if check_network:
            if not domain_resolves(domain):
                dropped["dead_domain"] += 1
                dropped_rows.append((row, "dead_domain"))
                continue
            if looks_parked_online(domain):
                dropped["parked_page"] += 1
                dropped_rows.append((row, "parked_page"))
                continue

        if domain in seen_domains:
            dropped["duplicate_domain"] += 1
            dropped_rows.append((row, "duplicate_domain"))
            continue
        seen_domains.add(domain)

        out = dict(row)
        out["domain_normalized"] = domain
        out["company_name_normalized"] = normalize_company_name(company)
        kept.append(out)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = OUT_DIR / f"clean-{stamp}.csv"
    tmp_path = out_path.with_suffix(".csv.tmp")

    fieldnames = [name for name, _, _ in CLEAN]
    with open(tmp_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(kept)
    tmp_path.rename(out_path)  # atomic: a crash mid-write never leaves a bad checkpoint

    print()
    print(f"Rows in:  {before}")
    print(f"Rows out: {len(kept)}")
    print(f"Dropped:  {before - len(kept)}")
    for reason, count in dropped.most_common():
        print(f"  {reason}: {count}")
    for row, reason in dropped_rows:
        label = (row.get("company_name") or "").strip() or "(no name)"
        domain = (row.get("domain") or "").strip() or "(no domain)"
        print(f"    - {label} [{domain}]: {reason}")
    if not check_network:
        print("note: network checks skipped (dead/parked-page detection needs --check-network)")
    print(f"\nWrote {out_path}")

    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "validate.py"), "clean", str(out_path)],
        capture_output=True, text=True,
    )
    print(result.stdout, end="")
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
