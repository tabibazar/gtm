---
name: clean
description: Stage 2, data cleaning. Dedupe, drop bad domains and incomplete rows, normalize names. Pure local logic, no vendors. Reads data/00-raw, writes data/01-clean.
---

# /clean

Clean a raw-stage CSV. No vendors, no model calls, deterministic script.

## Procedure

1. Pick the input: the file the user named, otherwise the newest CSV in
   `data/00-raw/`. If none exists, stop and say so.
2. Run: `python3 scripts/clean.py <input.csv>`. Add `--check-network` when
   the rows are real (it drops dead domains and detected parking pages);
   leave it off for fixtures.
3. The script validates the input against the raw schema first and refuses
   to run on a nonconforming file. Do not work around that; fix upstream.
4. Relay the printed report to the user verbatim: rows in, rows out, and
   the per-reason drop breakdown with the dropped rows listed.

## What the script does

- Normalizes domains (lowercase, strip scheme, www., path, port), then
  dedupes on the normalized domain, keeping the first occurrence.
- Drops rows missing company_name or domain, rows whose domain is not a
  plausible hostname, and parked-looking domains (keyword heuristic
  always; DNS and homepage checks with --check-network).
- Normalizes company names into company_name_normalized (legal suffixes
  stripped, lowercased); the display name column is left untouched.

## Output schema: clean

Written to `data/01-clean/clean-<timestamp>.csv`. All raw columns carried
forward, plus:

| column | type | required |
|--------|------|----------|
| domain_normalized | str | yes |
| company_name_normalized | str | yes |

The script self-validates its output against the clean schema and exits
nonzero if that fails. Never report success on a nonzero exit.
