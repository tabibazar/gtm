---
name: enrich
description: Stage 3, enrichment. Exa research per company: size, funding, stack, hiring, public dev-tooling statements, then ICP segment assignment with a reason. Reads data/01-clean, writes data/02-enriched. Requires EXA_API_KEY.
---

# /enrich

Enrich cleaned rows via the Exa MCP and assign each row to one ICP segment.

STATUS: not yet wired. If EXA_API_KEY is unset, stop and say so. Do not
fabricate enrichment values; a column you could not source stays empty.

## Procedure

1. Input: the file the user named, otherwise the newest CSV in
   `data/01-clean/`. Validate first:
   `python3 scripts/validate.py clean <input.csv>`. Stop on failure.
2. Per row, research via Exa (company site, careers page, funding
   announcements, blog, founder posts) and fill:
   - employee_count: best point estimate, empty if unknown.
   - funding_stage: from the enum; bootstrapped only with evidence,
     otherwise unknown.
   - tech_stack_signals: semicolon-separated, from job posts and repos.
   - hiring_engineers: yes only with a live engineering opening.
   - dev_tooling_statement: one sentence quoting or tightly paraphrasing
     a recent public statement about developer tooling or AI adoption,
     with enough context to cite in copy. Empty if none found.
3. Assign segment from the ICP definitions in CLAUDE.md, and write
   segment_reason: one sentence naming the evidence, not restating the
   definition.
4. Checkpoint every 50 rows by writing a partial file suffixed
   `-partial-<n>.csv`; the final file replaces nothing, partials are left
   in place for audit.
5. Write `data/02-enriched/enriched-<timestamp>.csv` via .tmp rename.
   Validate: `python3 scripts/validate.py enriched <output.csv>`.
6. Report: rows enriched, segment distribution, how many rows have a
   dev_tooling_statement (that number drives /write personalization), and
   Exa call count.

## Output schema: enriched

All clean columns carried forward, plus:

| column | type | required |
|--------|------|----------|
| employee_count | int | no |
| funding_stage | enum: pre_seed, seed, series_a, series_b, series_c_plus, bootstrapped, unknown | yes |
| tech_stack_signals | str, semicolon separated | no |
| hiring_engineers | enum: yes, no, unknown | yes |
| dev_tooling_statement | str | no |
| segment | enum: eng_leader, indie_dev, accessibility | yes |
| segment_reason | str, one sentence | yes |
| enriched_at | iso8601 | yes |
