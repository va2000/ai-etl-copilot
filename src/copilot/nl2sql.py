"""
NL -> Governed SQL
------------------
Translates natural-language questions into warehouse SQL grounded in a
semantic schema card. Generated SQL is parsed with sqlglot and restricted
to read-only SELECT statements before execution -- a hard requirement in
regulated healthcare analytics.
"""
from __future__ import annotations

import sys

import sqlglot
from sqlglot import exp

from .guardrails import detect_prompt_injection, audit_log

DEMO_SCHEMA_CARD = """
fact_claims(claim_id, member_sk, provider_sk, date_sk, paid_amount, denied_flag, denial_reason_code)
dim_provider(provider_sk, npi, provider_name, specialty, network_status)
dim_member(member_sk, plan_type, eligibility_status, region)  -- PHI-adjacent: aggregate only
dim_date(date_sk, calendar_date, fiscal_quarter, fiscal_year)
"""

SYSTEM_PROMPT = (
    "You translate analyst questions into ANSI SQL for a healthcare star schema. "
    "Use ONLY these tables:\n{schema_card}\n"
    "Rules: SELECT-only. Always aggregate PHI-adjacent fields. Return SQL only."
)


def validate_sql(sql: str) -> str:
    """Parse and enforce read-only policy. Raises ValueError on anything unsafe."""
    parsed = sqlglot.parse_one(sql, read="spark")
    if not isinstance(parsed, exp.Select):
        raise ValueError(f"Blocked non-SELECT statement: {parsed.key.upper()}")
    return parsed.sql(dialect="spark", pretty=True)


def ask(question: str, schema_card: str = DEMO_SCHEMA_CARD, llm=None) -> str:
    """End-to-end: screen input -> generate SQL -> validate -> audit."""
    if detect_prompt_injection(question):
        raise ValueError("Blocked: input failed prompt-injection screening.")

    if llm is None:
        # Lazy import so the repo works offline (tests / demo use a stub llm)
        from langchain_openai import AzureChatOpenAI
        from langchain.prompts import ChatPromptTemplate

        llm_chain = ChatPromptTemplate.from_messages(
            [("system", SYSTEM_PROMPT), ("user", "{question}")]
        ) | AzureChatOpenAI(deployment_name="gpt-4o", temperature=0)
        raw = llm_chain.invoke(
            {"schema_card": schema_card, "question": question}
        ).content
    else:
        raw = llm(SYSTEM_PROMPT.format(schema_card=schema_card), question)

    safe_sql = validate_sql(raw.strip().strip("`").removeprefix("sql").strip())
    audit_log(action="nl2sql", target=question)
    return safe_sql


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "Top 10 providers by denied-claim rate last fiscal quarter"
    print(ask(q))
