"""Offline demo of all three copilot engines using a stubbed LLM.

Run:  python demo.py
No API keys required -- swap the stub for AzureChatOpenAI in production.
"""
import json

from src.copilot.metadata_rag import MetadataRAG, TableProfile
from src.copilot.incident_rca import IncidentRCA, FailedRun
from src.copilot.nl2sql import validate_sql


def stub_llm(system: str, user: str) -> str:
    if "data-catalog" in system:
        return json.dumps({
            "table_description": "Adjudicated healthcare claims at claim-line grain.",
            "columns": [
                {"name": "claim_id", "description": "Unique claim identifier", "sensitivity": "internal"},
                {"name": "paid_amount", "description": "Amount paid to provider (USD)", "sensitivity": "internal"},
            ],
        })
    return ("Root cause: ADLS Gen2 SAS token expiry on the bronze landing path (high confidence). "
            "Remediation: rotate the token in Key Vault, re-run ingestion with backfill window. "
            "Cited incidents: [INC-1042], [INC-0987]")


def main() -> None:
    print("=== 1. Metadata RAG ===")
    rag = MetadataRAG(llm=stub_llm)
    rag.index_existing_docs(["claims table stores adjudicated Medicare/Medicaid claim lines"])
    profile = TableProfile(
        catalog="demo", schema="gold", table="fact_claims",
        columns=[{"name": "claim_id", "dtype": "string"}, {"name": "paid_amount", "dtype": "decimal(18,2)"}],
        row_count=15_000_000_000, lineage_upstream=["silver.claims_clean"],
    )
    print(json.dumps(rag.document_table(profile), indent=2))

    print("\n=== 2. NL2SQL validation gate ===")
    print(validate_sql("SELECT provider_name, COUNT(*) AS denials FROM fact_claims GROUP BY 1"))
    try:
        validate_sql("DELETE FROM fact_claims")
    except ValueError as e:
        print("Correctly blocked:", e)

    print("\n=== 3. Incident RCA ===")
    rca = IncidentRCA(llm=stub_llm)
    rca.index_incidents([
        {"id": "INC-1042", "pipeline": "claims_bronze", "error": "403 AuthorizationFailure ADLS",
         "root_cause": "expired SAS token", "fix": "rotate token in Key Vault"},
        {"id": "INC-0987", "pipeline": "eligibility_bronze", "error": "403 on abfss path",
         "root_cause": "expired SAS token", "fix": "rotate + add expiry alert"},
    ])
    print(rca.diagnose(FailedRun("run_991", "claims_bronze", "ingest",
                                 "HTTP 403 AuthorizationFailure abfss://bronze@lake.dfs.core.windows.net")))


if __name__ == "__main__":
    main()
