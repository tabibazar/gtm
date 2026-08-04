# avriz.io outbound GTM pipeline

Terminal-native outbound system for avriz.io, a voice-native agentic IDE
(one isolated machine per user, metered contextual-bandit LLM router, Goose
agent over ACP). Claude Code is the orchestrator. SOPs live as skills in
`.claude/skills/`. Vendors connect as MCP servers. Slash commands are the
human entry points.

## Hard rules

1. Every stage reads a CSV and writes a CSV. No stage holds state in the
   conversation. Outputs are timestamped files under `data/`; a stage never
   overwrites or edits an existing file, so a bad run can never destroy the
   previous checkpoint. Writes go to a `.tmp` file first, then rename.
2. Every skill declares its output schema in its SKILL.md as an explicit
   column list with types. `scripts/schema.py` is the authoritative copy.
   The next stage runs `python3 scripts/validate.py <stage> <file>` on its
   input before doing any work and fails loudly if columns are missing.
3. No em dashes anywhere: code, comments, docs, generated copy. Use commas,
   colons, or parentheses. `python3 scripts/check_style.py` enforces this.
4. No API keys in the repo. Everything reads from env. `.env` is
   gitignored; `.env.example` lists every variable.
5. Nothing sends without explicit human approval. `/launch` creates
   campaigns in draft or paused state only, then stops and prints a summary.
   `/analyze` tags and reports, it never sends.
6. Plain Python stdlib over dependencies. If a stage can be done with csv
   parsing and a model call, do not pull in a framework.

## Pipeline

| # | Command | Vendors | Reads | Writes | Schema |
|---|---------|---------|-------|--------|--------|
| 1 | /tam-map | Apollo, Exa | ICP filter args | data/00-raw/ | raw |
| 2 | /clean | none | data/00-raw/ | data/01-clean/ | clean |
| 3 | /enrich | Exa | data/01-clean/ | data/02-enriched/ | enriched |
| 4 | /contacts | Apollo, Findymail | data/02-enriched/ | data/03-contacts/ | contacts |
| 5 | /write | none | data/03-contacts/ | data/04-copy/ | copy |
| 6 | /launch | Instantly, HeyReach (via Composio) | data/04-copy/ | data/05-campaign/ | campaign |
| 7 | /analyze | Instantly, HeyReach (via Composio) | platform stats | data/06-analysis/ | analysis |

Vendor status: no accounts exist yet. All vendor stages must check for
their env keys at start and stop with a clear message if unset. Sending
platforms route through the Composio MCP router when wired.

## ICP definitions

### Segment: eng_leader

Engineering leaders at Series A or B startups with 10 to 60 engineers.
They care about team velocity and onboarding time.

Target titles, in priority order: VP Engineering, Head of Engineering,
Director of Engineering, CTO (only at companies under roughly 150 total
headcount), Engineering Manager (only when no VP-level title exists).

Value proposition: new engineers become productive by talking through the
codebase instead of reading stale onboarding docs. Every developer gets an
isolated machine, so nothing a new hire runs can break a shared
environment. The metered router shows LLM spend per task, so tooling cost
is visible per team instead of a surprise invoice.

Angle: onboarding time and velocity. Proof point: one isolated machine per
user plus voice-native flow from prompt to PR. CTA: a 20 minute demo run
against one of their real onboarding scenarios.

### Segment: indie_dev

Indie developers and solo founders already paying for Cursor, Claude Code,
or Windsurf. They care about flow state and cost per task.

Target titles: Founder, Co-Founder, Solo Founder, Indie Developer, or no
title filter at all (these are person-level rows, not company-level).

Value proposition: stay in flow by talking through changes instead of
context-switching to type prompts. The contextual-bandit router picks the
cheapest model that can complete each task and meters it, so cost per task
is visible and lower than a flat subscription burned on an expensive model.

Angle: flow state and cost per task, compared directly to what they pay
today. Proof point: metered per-task routing across LLMs. CTA: reply for
early access to the beta.

### Segment: accessibility

Developers with RSI, low vision, or mobility constraints, plus the
organizations that employ them.

Target titles: for organizations: Head of People, Accessibility Lead, plus
the eng_leader titles when an accommodation program is documented. For
individuals: no title filter; sourced through communities, not scraping.

Value proposition: a full IDE that is voice-native by design, not a
dictation add-on bolted onto a typing tool. Hands-free from prompt to PR.
For employers: an accommodation that is a tool developers actually want,
not a compliance checkbox.

Angle: first-class hands-free development. Proof point: voice-native end
to end, one isolated machine per user. CTA: a short conversation about how
their team handles accommodation setups today, or early access for
individuals.

## Tone rules

- Direct. Short sentences. Say the thing.
- No hype. The product claims are capability statements, not superlatives.
- Never imply a prior relationship that does not exist. No flattery unless
  it cites a specific, verifiable thing the person actually did.
- Every message references something specific from the enrichment columns.
  If a row has nothing specific, flag it, do not write filler.
- Honest claims only: avriz.io is pre-launch. Never invent customer
  numbers, benchmarks, or testimonials.

Banned words and phrases: revolutionary, game-changing, game changer,
cutting-edge, next-level, supercharge, unleash, unlock, 10x, seamless,
effortless, disrupt, best-in-class, world-class, "I hope this finds you
well", "quick question", "just circling back", "touching base", "huge fan
of your work", "love what you're doing", "I know you're busy".

## Sending limits

Target volume: 100 to 500 new contacts entering sequences per week.

Email (Instantly):
- Inboxes warm for at least 21 days before any campaign traffic.
- Max 30 new contacts per day per inbox.
- Max 90 new contacts per day across all inboxes.
- Sequences pause on reply, always.

LinkedIn (HeyReach), per seat:
- Max 20 connection requests per day, 100 per week.
- Max 25 messages per day.
- Connection note is the only unsolicited message; follow-ups only after
  the connection is accepted.

## CSV schema contract

`scripts/schema.py` is authoritative. Types: str, int, float, iso8601,
enum (legal values listed there). Required means non-empty in every row.
Each stage carries all upstream columns forward unchanged and appends its
own, so any checkpoint file is self-contained and auditable.

### raw (written by /tam-map, read by /clean)

Raw is dirty by design: incomplete vendor rows are expected here and
dropped by /clean, so company_name and domain are optional in this schema
only. They are required from the clean stage onward.

| column | type | required |
|--------|------|----------|
| company_name | str | no, /clean drops empties |
| domain | str | no, /clean drops empties |
| linkedin_url | str | no |
| location | str | no |
| source_vendor | enum: apollo, exa, manual, fixture | yes |
| source_query | str | yes |
| pulled_at | iso8601 | yes |

### clean (written by /clean, read by /enrich)

All raw columns, plus:

| column | type | required |
|--------|------|----------|
| domain_normalized | str | yes |
| company_name_normalized | str | yes |

### enriched (written by /enrich, read by /contacts)

All clean columns, plus:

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

### contacts (written by /contacts, read by /write)

All enriched columns, plus:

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

### copy (written by /write, read by /launch)

All contacts columns, plus:

| column | type | required |
|--------|------|----------|
| email_subject | str | flagged rows may be empty |
| email_opener_spintax | str, spintax on opener only | flagged rows may be empty |
| email_body_1 | str | flagged rows may be empty |
| email_body_2 | str | flagged rows may be empty |
| email_body_3 | str | flagged rows may be empty |
| linkedin_note | str, max 280 chars | flagged rows may be empty |
| personalization_source | str, enrichment column referenced | yes |
| copy_flag | enum: ok, needs_review_no_specific | yes |
| written_at | iso8601 | yes |

Email 1 is composed as opener plus body_1. Spintax variants ({a|b|c}) are
allowed in email_opener_spintax only, never in bodies.

### campaign (written by /launch, read by /analyze)

All copy columns, plus:

| column | type | required |
|--------|------|----------|
| campaign_id | str | yes |
| platform | enum: instantly, heyreach | yes |
| campaign_status | enum: draft, paused | yes |
| uploaded_at | iso8601 | yes |

### analysis (written by /analyze)

| column | type | required |
|--------|------|----------|
| campaign_id | str | yes |
| platform | enum: instantly, heyreach | yes |
| email | str | no |
| contact_linkedin_url | str | no |
| segment | enum | yes |
| reply_text | str | no |
| reply_sentiment | enum: positive, not_relevant, follow_up_later | yes |
| tagged_at | iso8601 | no |
