---
name: launch
description: Stage 6, campaign build. Create Instantly and HeyReach campaigns via the Composio MCP router, upload leads with variables mapped, leave everything in draft or paused. Never sends. Requires COMPOSIO_API_KEY.
---

# /launch

Stage campaigns on the sending platforms. This skill NEVER starts sending.

STATUS: not yet wired. Sending platforms route through the Composio MCP
router. If COMPOSIO_API_KEY is unset, stop and say so.

## Procedure

1. Input: the copy-stage file(s) the user named, otherwise the newest
   `copy-<segment>-*.csv` per segment in `data/04-copy/`. Validate each:
   `python3 scripts/validate.py copy <input.csv>`. Stop on failure.
2. Exclude rows where copy_flag is not ok, and rows without a usable
   channel destination (no verified or catch_all email for Instantly, no
   contact_linkedin_url for HeyReach). Report exclusions by reason.
3. Instantly, one campaign per segment:
   - Name: `avriz-<segment>-<date>`.
   - Sequence: email 1 as opener spintax plus body_1, email 2 at day 3,
     email 3 at day 7. Map custom variables from the CSV columns.
   - Schedule within the sending limits in CLAUDE.md (max 30 new
     contacts per day per inbox, 90 per day total).
   - Create PAUSED. Do not activate.
4. HeyReach, one campaign per segment: connection request with
   linkedin_note (280 char limit), limits per CLAUDE.md. Create DRAFT.
5. Write `data/05-campaign/campaign-<timestamp>.csv` via .tmp rename: all
   copy columns plus campaign_id, platform, campaign_status, uploaded_at.
   Validate with the campaign schema.
6. STOP. Print per campaign: platform, campaign ID, direct link, lead
   count, state (paused or draft), and scheduled daily volume. Then wait.
   A human flips campaigns live in the platform UI after review. This
   skill must never call any start, resume, or activate endpoint.

## Output schema: campaign

All copy columns carried forward, plus:

| column | type | required |
|--------|------|----------|
| campaign_id | str | yes |
| platform | enum: instantly, heyreach | yes |
| campaign_status | enum: draft, paused | yes |
| uploaded_at | iso8601 | yes |
