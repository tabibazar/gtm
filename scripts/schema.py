"""Single source of truth for the CSV schema contract.

Every stage validates its input against the upstream stage's schema before
doing any work, and validates its own output before declaring success.
The tables in CLAUDE.md and each SKILL.md mirror this file. If you change
a column here, update those docs in the same commit.

Column tuple: (name, type, required_nonempty)
Types: str | int | float | iso8601 | enum:<enum_name>
required_nonempty=True means every row must have a non-empty value.
Optional int/float/iso8601 columns may be empty; if present they must parse.
"""

ENUMS = {
    "source_vendor": ["apollo", "exa", "manual", "fixture"],
    "funding_stage": [
        "pre_seed", "seed", "series_a", "series_b",
        "series_c_plus", "bootstrapped", "unknown",
    ],
    "hiring_engineers": ["yes", "no", "unknown"],
    "segment": ["eng_leader", "indie_dev", "accessibility"],
    "email_status": ["verified", "catch_all", "not_found", "skipped"],
    "email_source": ["apollo", "findymail", "none"],
    "copy_flag": ["ok", "needs_review_no_specific"],
    "platform": ["instantly", "heyreach"],
    "campaign_status": ["draft", "paused"],
    "reply_sentiment": ["positive", "not_relevant", "follow_up_later"],
}

# Raw is dirty by design: vendors return incomplete rows, and /clean is the
# stage that drops them. So company_name and domain are optional here and
# become required from the clean stage onward.
RAW = [
    ("company_name", "str", False),
    ("domain", "str", False),
    ("linkedin_url", "str", False),
    ("location", "str", False),
    ("source_vendor", "enum:source_vendor", True),
    ("source_query", "str", True),
    ("pulled_at", "iso8601", True),
]

CLEAN = [
    (name, col_type, True if name in ("company_name", "domain") else required)
    for name, col_type, required in RAW
] + [
    ("domain_normalized", "str", True),
    ("company_name_normalized", "str", True),
]

ENRICHED = CLEAN + [
    ("employee_count", "int", False),
    ("funding_stage", "enum:funding_stage", True),
    ("tech_stack_signals", "str", False),
    ("hiring_engineers", "enum:hiring_engineers", True),
    ("dev_tooling_statement", "str", False),
    ("segment", "enum:segment", True),
    ("segment_reason", "str", True),
    ("enriched_at", "iso8601", True),
]

CONTACTS = ENRICHED + [
    ("contact_name", "str", False),
    ("contact_title", "str", False),
    ("contact_linkedin_url", "str", False),
    ("email", "str", False),
    ("email_status", "enum:email_status", True),
    ("email_source", "enum:email_source", True),
    ("contact_cost_usd", "float", True),
    ("contacts_found_at", "iso8601", True),
]

COPY = CONTACTS + [
    ("email_subject", "str", False),
    ("email_opener_spintax", "str", False),
    ("email_body_1", "str", False),
    ("email_body_2", "str", False),
    ("email_body_3", "str", False),
    ("linkedin_note", "str", False),
    ("personalization_source", "str", True),
    ("copy_flag", "enum:copy_flag", True),
    ("written_at", "iso8601", True),
]

CAMPAIGN = COPY + [
    ("campaign_id", "str", True),
    ("platform", "enum:platform", True),
    ("campaign_status", "enum:campaign_status", True),
    ("uploaded_at", "iso8601", True),
]

ANALYSIS = [
    ("campaign_id", "str", True),
    ("platform", "enum:platform", True),
    ("email", "str", False),
    ("contact_linkedin_url", "str", False),
    ("segment", "enum:segment", True),
    ("reply_text", "str", False),
    ("reply_sentiment", "enum:reply_sentiment", True),
    ("tagged_at", "iso8601", False),
]

SCHEMAS = {
    "raw": RAW,
    "clean": CLEAN,
    "enriched": ENRICHED,
    "contacts": CONTACTS,
    "copy": COPY,
    "campaign": CAMPAIGN,
    "analysis": ANALYSIS,
}
