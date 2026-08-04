---
name: write
description: Stage 5, copywriting. One invocation per segment. 3-step email sequence plus LinkedIn note, personalized from enrichment columns, spintax on opener only. Reads data/03-contacts, writes data/04-copy.
---

# /write

Write outbound copy for ONE segment. Never run one generic prompt across
all rows: the argument names the segment (eng_leader, indie_dev, or
accessibility), and each segment uses its own angle, proof point, and CTA
from CLAUDE.md. Run the skill once per segment present in the data.

## Procedure

1. Pick the input: the file the user named, otherwise the newest CSV in
   `data/03-contacts/`. Validate before any work:
   `python3 scripts/validate.py contacts <input.csv>`. Stop on failure.
2. Filter to rows where segment equals the requested segment. Say how many
   rows matched.
3. For each row, find the personalization source, in priority order:
   dev_tooling_statement, tech_stack_signals, hiring_engineers (only if
   yes, and only for eng_leader). Record the chosen column name in
   personalization_source.
4. If the row has nothing specific (all three empty or unusable), set
   copy_flag to needs_review_no_specific, leave every copy column empty,
   set personalization_source to none. Do not write filler. Ever.
5. For rows with a specific: write the sequence per the format below,
   obeying every tone rule and the banned phrase list in CLAUDE.md.
6. Write output with the csv module (never hand-format CSV) to
   `data/04-copy/copy-<segment>-<timestamp>.csv`: all input columns
   carried forward plus the copy columns. Write to a .tmp file, rename.
7. Validate the output: `python3 scripts/validate.py copy <output.csv>`
   and `python3 scripts/check_style.py`. Then report: rows written,
   rows flagged, and 2 sample sequences for the user to review.

## Copy format

- email_subject: lowercase-first, specific, under 6 words, no clickbait.
- email_opener_spintax: exactly 3 variants as {a|b|c}. Each variant states
  the specific thing from the personalization source in one sentence.
  Spintax is allowed here ONLY, never in bodies.
- email_body_1: value prop tied to the specific, then the segment CTA.
  40 to 80 words. Email 1 sends as opener plus body_1.
- email_body_2 (day 3): different proof point, re-reference the specific
  briefly, soft CTA. 40 to 70 words.
- email_body_3 (day 7): direct breakup note, no guilt tactics. Under 50
  words.
- linkedin_note: max 280 characters, references the specific, no pitch
  stacking, states who is reaching out and why.
- Sign-off is Reza, founder of avriz.io. Honest claims only: the product
  is pre-launch, so never invent customers, metrics, or benchmarks.

## Output schema: copy

Written to `data/04-copy/copy-<segment>-<timestamp>.csv`. All contacts
columns carried forward, plus:

| column | type | required |
|--------|------|----------|
| email_subject | str | empty only when flagged |
| email_opener_spintax | str | empty only when flagged |
| email_body_1 | str | empty only when flagged |
| email_body_2 | str | empty only when flagged |
| email_body_3 | str | empty only when flagged |
| linkedin_note | str, max 280 chars | empty only when flagged |
| personalization_source | str | yes |
| copy_flag | enum: ok, needs_review_no_specific | yes |
| written_at | iso8601 | yes |
