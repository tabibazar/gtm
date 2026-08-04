---
name: contacts
description: Stage 4, contact finding. Segment-aware titles, Apollo first, Findymail only on a miss, cost tracked per verified email. Reads data/02-enriched, writes data/03-contacts. Requires APOLLO_API_KEY, FINDYMAIL_API_KEY.
---

# /contacts

Find the right person and a verified email per row, cheapest source first.

STATUS: not yet wired. If APOLLO_API_KEY or FINDYMAIL_API_KEY is unset,
stop and say which. Never guess or pattern-construct email addresses.

## Title targeting by segment

Read the segment column per row and target accordingly (full definitions
in CLAUDE.md):

- eng_leader: VP Engineering, Head of Engineering, Director of
  Engineering; CTO only under roughly 150 headcount; Engineering Manager
  only when nothing VP-level exists.
- indie_dev: Founder, Co-Founder, or the individual themselves; these rows
  are person-level, often the contact IS the company.
- accessibility: Head of People or Accessibility Lead where one exists,
  else the eng_leader titles; individuals only via opt-in community
  sources, never scraped.

## Waterfall

1. Apollo people search by title at the company; take the best-matching
   person and Apollo's email if it comes back verified. Record
   email_source=apollo and Apollo's per-contact cost.
2. Only on a miss (no email, or status below verified): Findymail lookup
   for that person. Record email_source=findymail and its cost.
3. Still nothing: email_status=not_found, email_source=none, cost still
   recorded (failed lookups cost money too).
4. Row skipped by policy (for example accessibility individuals):
   email_status=skipped.

Track contact_cost_usd per row. At the end print: total spend, verified
count, and cost per verified email, split by source.

## Procedure

1. Input: newest CSV in `data/02-enriched/` unless named. Validate:
   `python3 scripts/validate.py enriched <input.csv>`. Stop on failure.
2. Run the waterfall per row, checkpointing every 50 rows as in /enrich.
3. Write `data/03-contacts/contacts-<timestamp>.csv` via .tmp rename.
   Validate: `python3 scripts/validate.py contacts <output.csv>`.
4. Report counts by email_status and the cost summary.

## Output schema: contacts

All enriched columns carried forward, plus:

| column | type | required |
|--------|------|----------|
| contact_name | str | no |
| contact_title | str | no |
| contact_linkedin_url | str | no |
| email | str | no |
| email_status | enum: verified, catch_all, not_found, skipped | yes |
| email_source | enum: apollo, findymail, none | yes |
| contact_cost_usd | float | yes |
| contacts_found_at | iso8601 | yes |
