# gtm

Terminal-native outbound GTM pipeline for [avriz.io](https://avriz.io), a
voice-native agentic IDE. Claude Code orchestrates, SOPs live as skills,
vendors connect as MCP servers, slash commands are the entry points.

Read CLAUDE.md first: it holds the hard rules, the three ICP definitions,
tone rules, sending limits, and the CSV schema contract. This README is
just the map.

## Pipeline

```
/tam-map     Apollo + Exa      -> data/00-raw/        (raw)
/clean       no vendors        -> data/01-clean/      (clean)
/enrich      Exa               -> data/02-enriched/   (enriched)
/contacts    Apollo + Findymail-> data/03-contacts/   (contacts)
/write       no vendors        -> data/04-copy/       (copy, per segment)
/launch      Composio router   -> data/05-campaign/   (campaign, draft/paused only)
/analyze     Composio router   -> data/06-analysis/   (analysis, report + tags)
```

Every stage reads a CSV and writes a timestamped CSV. Nothing is
overwritten, nothing sends without human approval, and every stage
validates its input columns before doing any work:

```
python3 scripts/validate.py <stage> <file.csv>
```

## Status

Built and proven on fixtures: `/clean` and `/write`, plus the schema
contract (`scripts/schema.py`, `scripts/validate.py`) and the style gate
(`scripts/check_style.py`).

Not yet wired: all vendor stages. No vendor accounts exist yet; each
vendor skill checks its env key and stops if unset. Sending platforms
will route through the Composio MCP router (see `.mcp.json.example`,
endpoints to confirm at signup). Copy `.env.example` to `.env` when keys
exist.

## Demo on fixtures

```
python3 scripts/clean.py fixtures/raw-fake-20.csv
python3 scripts/validate.py contacts fixtures/contacts-fake.csv
python3 scripts/check_style.py
```

`fixtures/raw-fake-20.csv` is a fake 20 row seed with planted problems
(duplicates, missing fields, an invalid domain, a parked domain).
`fixtures/contacts-fake.csv` simulates enrichment and contact output on
the cleaned rows, using the reserved .example TLD throughout.
`fixtures/demo/` holds the checkpoint outputs of the proof run, including
per-segment copy with two rows correctly flagged for having nothing
specific to personalize on.
