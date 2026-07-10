# 🤖 AI ETL Copilot — GenAI-Powered Data Engineering Automation

> **RAG-powered copilot that automates metadata documentation, natural-language-to-SQL, and pipeline failure root-cause analysis using Azure OpenAI, LangChain, and vector search — modeled on production AI workflows built for a healthcare lakehouse processing 15B+ records daily.**

![Python](https://img.shields.io/badge/Python-3.11-blue) ![LangChain](https://img.shields.io/badge/LangChain-0.2-1C3C3C) ![Azure OpenAI](https://img.shields.io/badge/Azure%20OpenAI-GPT--4o-0078D4) ![Databricks](https://img.shields.io/badge/Databricks-Mosaic%20AI-FF3621) ![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF) ![License](https://img.shields.io/badge/License-MIT-lightgrey)

## 💼 The Business Problem

Data engineering teams spend 30–50% of their time on repetitive work: writing boilerplate SQL, documenting tables for governance, and root-causing pipeline failures at 2 AM. In regulated healthcare environments, undocumented datasets also create HIPAA audit risk.

This project is a production-style **AI copilot for data platforms** with three engines:

1. **Metadata RAG** — auto-generates audit-ready table/column documentation from schema + profiling + retrieved context
2. **NL2SQL** — translates analyst questions into governed, validated, SELECT-only SQL against a semantic catalog
3. **Incident RCA** — embeds a new failure signature and retrieves the most similar historical incidents + runbooks for a grounded root-cause hypothesis

All three sit behind **Responsible AI guardrails**: PII/PHI masking, prompt-injection screening, SQL validation via `sqlglot`, and structured audit logging.

## 🏗️ Architecture

```mermaid
flowchart LR
    A[Unity Catalog / INFORMATION_SCHEMA] -->|schema + lineage| B[Metadata Extractor]
    C[Pipeline Logs & Runbooks] --> D[Chunking + Embeddings]
    B --> D
    D --> E[(Vector Store<br/>FAISS / Databricks Vector Search)]
    F[User: NL question or failed run ID] --> G[LangChain RAG Chain]
    E -->|top-k context| G
    G --> H[Azure OpenAI GPT-4o]
    H --> I[Grounded answer: docs / SQL / RCA<br/>with source citations]
    I --> J[Guardrails: PII scan, SQL validation, audit log]
```

## ✨ Modules & Impact Patterns

| Module | What it does | Production impact pattern |
|---|---|---|
| `metadata_rag.py` | Column-level docs with business context | ~60% less manual documentation effort |
| `nl2sql.py` | NL → validated, read-only SQL | Self-service analytics for non-SQL users |
| `incident_rca.py` | Failure → similar incidents → grounded RCA | ~40% faster mean-time-to-resolution |
| `guardrails.py` | PHI masking, injection defense, audit trail | HIPAA-aligned Responsible AI controls |

## 🚀 Quickstart

```bash
git clone https://github.com/varun-balsu/ai-etl-copilot.git
cd ai-etl-copilot
pip install -r requirements.txt
cp config/settings.example.yaml config/settings.yaml   # add Azure OpenAI creds

# Run the offline demo (no API key needed — uses stubbed LLM)
python demo.py

# With real Azure OpenAI:
python -m src.copilot.nl2sql "Top 10 providers by denied-claim rate last fiscal quarter"
```

## 🧠 Design Decisions

- **Retrieval over fine-tuning** — schemas change daily; RAG keeps answers current without retraining cost.
- **Generated SQL is validated, never blindly executed** — parsed with `sqlglot`, restricted to SELECT, dry-run before a human sees it.
- **Every answer carries citations** — responses reference the exact table/runbook chunks used, making outputs auditable (critical in healthcare).
- **Pluggable vector backend** — FAISS locally, Databricks Vector Search in production; the interface is identical.
- **PHI never reaches the LLM** — regex + pattern maskers scrub SSN/MBI/DOB/phone/email before embedding or prompting.

## 📁 Project Structure

```
ai-etl-copilot/
├── src/
│   ├── copilot/
│   │   ├── metadata_rag.py    # Auto-documentation engine
│   │   ├── nl2sql.py          # NL → governed SQL
│   │   ├── incident_rca.py    # Failure root-cause analysis
│   │   └── guardrails.py      # Responsible AI controls
│   └── ingestion/
│       └── schema_extractor.py
├── tests/
├── config/
├── demo.py
└── .github/workflows/ci.yml
```

## 🛠️ Tech Stack
Python · LangChain · Azure OpenAI (GPT-4o + text-embedding-3-large) · FAISS / Databricks Vector Search · sqlglot · Databricks Mosaic AI Agent Framework patterns · pytest · GitHub Actions

---
👤 **Varun Balsu** — Senior Data Engineer | [LinkedIn](https://www.linkedin.com/in/varun-balsu-81b998165/) | varunb1901@gmail.com
