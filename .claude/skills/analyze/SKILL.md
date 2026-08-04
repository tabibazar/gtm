---
name: analyze
description: Stage 7, analysis. Pull campaign stats from Instantly and HeyReach via Composio, classify replies by sentiment, tag them back, report what converts and one copy change to test. Writes data/06-analysis. Requires COMPOSIO_API_KEY.
---

# /analyze

Read results, classify replies, propose the next test. Tags in-platform
after approval; never sends anything.

STATUS: not yet wired. If COMPOSIO_API_KEY is unset, stop and say so.

## Procedure

1. Load the newest campaign-stage CSV from `data/05-campaign/` to know
   which campaign IDs exist. Validate it first with the campaign schema.
2. Pull per-campaign stats from both platforms via Composio: sent,
   opens where available, replies, connection accepts, bounces.
3. Classify every reply into exactly one of: positive, not_relevant,
   follow_up_later. Judge from the reply text alone, no wishful upgrades:
   an objection is not_relevant, a "ping me next quarter" is
   follow_up_later, only real interest is positive.
4. Write `data/06-analysis/analysis-<timestamp>.csv` (analysis schema)
   via .tmp rename, one row per reply, plus a companion report at
   `data/06-analysis/report-<timestamp>.md`. Validate the CSV.
5. Show the user the proposed tags, then STOP and wait for approval
   before writing any tag back to Instantly or HeyReach. After approval,
   tag and fill tagged_at.
6. Report, in this order:
   - Which segment is converting: replies and positive rate per segment.
   - Which subject lines are winning, with reply rates.
   - Exactly ONE concrete copy change to test next, stated as a testable
     hypothesis (what to change, in which segment, expected effect).

## Output schema: analysis

| column | type | required |
|--------|------|----------|
| campaign_id | str | yes |
| platform | enum: instantly, heyreach | yes |
| email | str | no |
| contact_linkedin_url | str | no |
| segment | enum: eng_leader, indie_dev, accessibility | yes |
| reply_text | str | no |
| reply_sentiment | enum: positive, not_relevant, follow_up_later | yes |
| tagged_at | iso8601 | no |
