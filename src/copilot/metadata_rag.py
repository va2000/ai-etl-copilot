"""
Metadata RAG Engine
-------------------
Auto-generates business-friendly, audit-ready documentation for warehouse
tables and columns by combining schema introspection, profiled sample data,
and retrieval over existing documentation/runbooks.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from .guardrails import mask_pii, audit_log


@dataclass
class TableProfile:
    catalog: str
    schema: str
    table: str
    columns: list  # [{name, dtype, null_pct, distinct_pct}]
    row_count: int = 0
    lineage_upstream: list = field(default_factory=list)


DOC_SYSTEM_PROMPT = (
    "You are a healthcare data-catalog assistant. Generate concise, audit-ready "
    "documentation using ONLY the provided schema, profile stats, and retrieved "
    "context. Never invent PHI examples. Return strict JSON: "
    '{"table_description": str, "columns": [{"name": str, "description": str, "sensitivity": "public|internal|phi"}]}'
)


class MetadataRAG:
    """Retrieval-augmented documentation generator with pluggable backends."""

    def __init__(self, llm=None, embed_fn=None):
        self.llm = llm            # callable(system, user) -> str  (or LangChain chain)
        self.embed_fn = embed_fn  # callable(list[str]) -> vectors
        self._docs: list[str] = []
        self._store = None

    def index_existing_docs(self, docs: list) -> None:
        """Embed prior data-dictionary entries / runbooks for retrieval."""
        self._docs = [mask_pii(d) for d in docs]
        if self.embed_fn is not None:
            import faiss
            import numpy as np
            vecs = np.array(self.embed_fn(self._docs), dtype="float32")
            self._store = faiss.IndexFlatL2(vecs.shape[1])
            self._store.add(vecs)

    def _retrieve(self, query: str, k: int = 4) -> str:
        if self._store is None or self.embed_fn is None:
            # keyword fallback keeps the engine usable offline
            hits = [d for d in self._docs if any(w in d.lower() for w in query.lower().split())]
            return "\n---\n".join(hits[:k]) or "(no prior documentation found)"
        import numpy as np
        qv = np.array(self.embed_fn([query]), dtype="float32")
        _, idx = self._store.search(qv, k)
        return "\n---\n".join(self._docs[i] for i in idx[0] if i >= 0)

    def document_table(self, profile: TableProfile) -> dict:
        fqtn = f"{profile.catalog}.{profile.schema}.{profile.table}"
        context = self._retrieve(f"documentation for {fqtn} {profile.table}")
        user_prompt = (
            f"Table: {fqtn}\nRow count: {profile.row_count}\n"
            f"Upstream lineage: {', '.join(profile.lineage_upstream) or 'n/a'}\n"
            f"Columns & profile:\n{json.dumps(profile.columns, indent=2)}\n\n"
            f"Retrieved documentation context:\n{context}"
        )
        raw = self.llm(DOC_SYSTEM_PROMPT, user_prompt)
        audit_log(action="document_table", target=fqtn)
        return json.loads(raw)
