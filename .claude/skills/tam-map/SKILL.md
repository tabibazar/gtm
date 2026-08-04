---
name: tam-map
description: Stage 1, TAM mapping. Query Apollo and Exa for companies matching ICP filters, write auditable raw rows. Writes data/00-raw. Vendor stage, requires APOLLO_API_KEY and EXA_API_KEY.
---

# /tam-map

Build the raw universe for one ICP segment from Apollo and Exa.

STATUS: not yet wired. No vendor accounts exist. Check env first:
if APOLLO_API_KEY or EXA_API_KEY is unset, stop and tell the user which
key is missing. Do not mock vendor responses into data/00-raw.

## Arguments

ICP filters, for example: `/tam-map eng_leader us series_a,series_b 10-60`.
At minimum a segment name; everything else defaults from the ICP
definition in CLAUDE.md.

## Procedure

1. Translate the filters into vendor queries:
   - Apollo: organization search (headcount range, funding stage, geo,
     engineering hiring signal where the segment calls for it).
   - Exa: semantic search for companies matching the segment description
     (and for accessibility, communities and orgs with documented
     accommodation programs; individuals are never scraped).
2. Record the exact query string sent to each vendor. Every output row
   carries source_vendor and source_query so any row can be audited back
   to where it came from.
3. Page through results respecting vendor rate limits. Target volume per
   CLAUDE.md is 100 to 500 contacts per week; do not pull more than about
   2x the weekly target in one run.
4. Write all rows (dupes included, /clean handles them) to
   `data/00-raw/raw-<segment>-<timestamp>.csv` via .tmp rename. Never
   touch existing files.
5. Validate: `python3 scripts/validate.py raw <output.csv>`. Report row
   count per vendor and the queries used.

## Output schema: raw

Incomplete vendor rows are expected and allowed here; /clean drops them.

| column | type | required |
|--------|------|----------|
| company_name | str | no, /clean drops empties |
| domain | str | no, /clean drops empties |
| linkedin_url | str | no |
| location | str | no |
| source_vendor | enum: apollo, exa, manual, fixture | yes |
| source_query | str | yes |
| pulled_at | iso8601 | yes |
