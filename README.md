# Enterprise Knowledge Assistant

A bilingual (English / Spanish) document question-answering workbench built with FastAPI, React, SQLite, optional PostgreSQL/pgvector, and adapters for Ollama or OpenAI.

[Español](README.es.md) · [Architecture and interview notes](ARCHITECTURE.md)

## Application preview

![Verified workspace with a synthetic handbook answer and citation](docs/workspace.webp)

## What it does

- Register and sign in; passwords are salted PBKDF2 hashes, sessions are expiring opaque tokens stored hashed.
- Import text PDFs, DOCX, XLSX, TXT, Markdown and CSV (10 MB limit). Each chunk preserves its page, paragraph, section or spreadsheet row.
- Private documents are visible only to their owner; shared documents are visible to registered users. Access control filters candidates **before** retrieval.
- Ask questions, see sources and relevance, review your own conversation history, and abstain when evidence is missing.
- Demo mode requires no AI model or key. It is an extractive lexical baseline, not a generative LLM. Ollama and OpenAI modes use real embeddings and a grounded JSON answer prompt.
- Bilingual interface and synthetic employee handbook for reproducible evaluation.

## Quick start (Windows / macOS / Linux)

Requires Python 3.12 and Node.js 22+. In a terminal:

```bash
git clone https://github.com/Gutti22/enterprise-rag-assistant.git
cd enterprise-rag-assistant
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Copy .env.example to .env (Windows: Copy-Item .env.example .env)
cp .env.example .env
cd frontend
npm ci
npm run build
cd ..
uvicorn app.main:app --env-file .env --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Create an account, load the demo handbook, then ask “How many vacation days?” or “What is the training allowance?”. Swagger API: http://127.0.0.1:8000/docs.

## AI providers

| Configuration in .env | Setup |
| --- | --- |
| `AI_PROVIDER=demo` | No setup or external calls. Extractive baseline. |
| `AI_PROVIDER=ollama` | Install Ollama locally, run `ollama pull llama3.2` and `ollama pull nomic-embed-text`. Use the model variables in .env for alternatives. |
| `AI_PROVIDER=openai` | Set `OPENAI_API_KEY` in your local .env. API usage may incur charges. Do not commit the key. |

Live providers receive candidate source passages/questions or chunks for embedding. Do not send confidential documents to external services without authorization. Switching embedding models re-indexes uncached chunks on demand.

## Docker

Copy .env.example to .env, then:

```bash
docker compose up --build
```

For local Ollama inside Docker, set `AI_PROVIDER=ollama`, then run:

```bash
docker compose --profile ollama up -d --build
docker compose exec ollama ollama pull llama3.2
docker compose exec ollama ollama pull nomic-embed-text
```

Compose includes PostgreSQL with pgvector. Application metadata, permissions and vector cache are kept in SQLite; optional pgvector computes cosine distances over ACL-filtered candidates in a transaction-local table. Default non-Docker mode computes cosine similarity in Python. This is a portfolio architecture, not a distributed production vector index.

## Evaluation and tests

```bash
python -m unittest discover -s tests -v
python evaluate.py --output evaluation-results.json
```

Verified locally: 11 automated tests passed, React production build passed, and Chromium browser smoke test verified account registration, loading demo documents, asking a question, citations, language switching and logout.

The checked-in evaluation dataset contains 50 answerable paraphrases of ten synthetic facts and five unanswerable questions. It checks gold answer text plus a citation (or abstention); it does not measure broad semantic accuracy or prove production readiness. See [the reproducible demo results](demo/evaluation-results.json). The evaluator tests the currently configured provider and may make paid calls in OpenAI mode. CI uses demo mode.

## API

| Method | Route | Purpose |
|---|---|---|
| POST | /api/register, /api/login | Create account or session |
| POST | /api/logout | Revoke token |
| GET/POST | /api/documents | List or upload documents |
| DELETE | /api/documents/{id} | Owner-only deletion |
| POST | /api/demo | Import synthetic handbook |
| POST | /api/ask | Retrieve and answer with citations |
| GET | /api/history | User's history |
| GET | /api/health | Provider and storage status |

## Scope and limitations

This is a local portfolio application. It has no SSO, OCR, rate limiting, tenant isolation, malware scanning, persistent production vector index or independent LLM judge. “Shared” means all registered accounts, not an enterprise group. Citation IDs are validated but a live model can still misinterpret source text; users must verify answers. Live model and Docker configurations require credentials/model downloads and have not been validated against real endpoints in the development environment.
