# Architecture / Arquitectura

```mermaid
flowchart LR
    UI[React bilingual UI] --> API[FastAPI]
    API --> AUTH[PBKDF2 and sessions]
    API --> INGEST[Document extraction and chunking]
    INGEST --> DB[(SQLite metadata and chunks)]
    API --> ACL[Document ACL]
    ACL --> DB
    ACL --> RET[Retrieval and ranking]
    RET --> V[Optional pgvector ranking]
    RET --> EMB[Ollama or OpenAI embeddings]
    RET --> GEN[Grounded answer adapter]
    GEN --> API
```

## Interview discussion / Preguntas para entrevista
- **Why RAG rather than fine-tuning? / ¿Por qué RAG?** Retrieval lets knowledge change without retraining and preserves evidence. RAG permite actualizar el conocimiento sin reentrenar y conservar evidencia.
- **How is access controlled? / ¿Cómo se controlan permisos?** Filter chunks by ownership/shared flag before indexing or ranking for a user. Los fragmentos se filtran por permisos antes de recuperar evidencia.
- **How are unsupported answers prevented? / ¿Cómo evitar respuestas sin evidencia?** Relevance thresholds, bounded sources, validated citation IDs, and explicit abstention. Umbrales, fuentes acotadas, validación de citas y abstención.
- **How is it validated? / ¿Cómo se valida?** API tests exercise sign-in, isolation, document deletion, shared permissions and abstention; a synthetic benchmark checks expected text. A production evaluation would add human-reviewed faithfulness, recall@k, multilingual real-document sets and prompt injection testing.
- **Tradeoffs / Compromisos:** SQLite and temporary pgvector ranking simplify deployment and isolation, but scanning all accessible chunks does not scale. Production would use a durable, tenant-scoped vector index, background ingestion, roles, audit logs, quotas and observability.

## Code map / Mapa del código
- app/main.py — HTTP API and access control / API HTTP y permisos
- app/storage.py — persistence and sessions / persistencia y sesiones
- app/documents.py — extraction / extracción
- app/retrieval.py — retrieval and answer / recuperación y respuesta
- app/ai.py — provider adapter / adaptador de proveedor
- frontend/src/main.jsx — bilingual React UI / interfaz bilingüe
- evaluate.py — deterministic evaluation / evaluación reproducible
