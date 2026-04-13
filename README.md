# PharmaOps Intelligence

AI-Powered Deviation, CAPA & GMP Audit Intelligence Platform.  
100% On-Premise. Zero External APIs. Runs on NVIDIA L4 GPU.

## Architecture

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Frontend | Next.js 14 | Premium dark-themed dashboard |
| Backend | FastAPI | REST API, RAG engine, audit scoring |
| LLM | Qwen3-14B via llama.cpp | Root cause analysis, CAPA drafting |
| Embeddings | nomic-embed-text via Ollama | 768-dim dense vectors |
| Search | OpenSearch 2.12 | Hybrid BM25 + kNN with RRF fusion |
| Graph DB | Neo4j 5 | Cross-document knowledge graph |
| RDBMS | PostgreSQL 16 | Audit logs, metadata, CAPA drafts |
| OCR | Docling | GPU-accelerated document parsing |
| Pipeline | Langflow | Visual RAG orchestration (optional) |

## Quick Start (Remote L4 GPU Server)

```bash
# 1. Clone/copy this folder to the GPU server
scp -r pharmaops-intelligence/ user@gpu-server:~/

# 2. SSH into the server
ssh user@gpu-server

# 3. Run the setup script (installs Docker, downloads model, starts everything)
cd pharmaops-intelligence
chmod +x setup.sh
./setup.sh
```

That is it. The script will:
- Verify GPU and install Docker + NVIDIA Container Toolkit
- Download Qwen3-14B GGUF model (~9 GB)
- Pull nomic-embed-text embedding model
- Start all 9 Docker services
- Initialize PostgreSQL and OpenSearch indexes

## Access Points

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |
| OpenSearch | https://localhost:9200 |
| Neo4j Browser | http://localhost:7474 |
| Langflow | http://localhost:7860 |
| llama.cpp | http://localhost:8080 |

## Features

### 1. Deviation Q&A (Chat)
- Ask natural language questions about your facility documents
- Hybrid search: BM25 keyword + semantic kNN with RRF fusion
- Streaming responses with document citations
- Full audit trail of every query

### 2. CAPA Drafting
- Input a deviation description
- AI generates structured 5-Why root cause analysis
- Cross-references similar historical deviations
- Outputs corrective/preventive actions with regulatory references
- Saved in PostgreSQL for review workflow

### 3. Audit Readiness Dashboard
- Real-time Audit Readiness Score (0-100)
- Open deviations and overdue CAPAs tracking
- Root cause pattern analysis
- SOP review alerts
- Deviation trend charts

### 4. Audit Briefing Generator
- Select regulatory body (FDA/WHO/MHRA/CDSCO)
- AI synthesizes facility data into structured risk briefing
- Critical/moderate risk identification with evidence
- Immediate action items with owners and timelines
- Snapshots saved for audit history

### 5. Document Management
- Drag-and-drop upload (PDF, DOCX, TXT, XLSX)
- Docling OCR with table extraction
- Automatic classification (deviation/CAPA/SOP/batch record/audit)
- Semantic chunking + embedding + indexing pipeline
- Neo4j knowledge graph updates

## Project Structure

```
pharmaops-intelligence/
  .env                    # Environment config (copy from .env.production)
  .env.production         # Production config for Docker
  docker-compose.yml      # Full 9-service stack
  setup.sh                # One-command GPU server setup

  backend/
    main.py               # FastAPI app entry point
    config.py             # Pydantic settings
    Dockerfile
    requirements.txt
    models/
      database.py         # SQLAlchemy models (PostgreSQL)
      schemas.py          # Pydantic request/response schemas
      graph.py            # Neo4j Cypher query templates
    services/
      llm_service.py      # Qwen3 via llama.cpp
      search_service.py   # OpenSearch hybrid search
      embedding_service.py # Ollama embeddings
      ingest_service.py   # Docling parse -> chunk -> embed -> index
      graph_service.py    # Neo4j operations
      audit_service.py    # KPI computation and audit scoring
    routers/
      query.py            # SSE streaming Q&A
      capa.py             # CAPA generation
      dashboard.py        # KPIs and trends
      audit.py            # Audit briefing
      ingest.py           # Document upload
      documents.py        # Document management
    prompts/
      deviation_qa.py     # Deviation Q&A system prompt
      capa_draft.py       # CAPA drafting system prompt
      audit_briefing.py   # Audit briefing system prompt
      sop_qa.py           # SOP Q&A system prompt

  frontend/
    Dockerfile
    package.json
    next.config.js
    src/
      lib/api.js          # API client
      app/
        layout.js         # Sidebar + Header
        globals.css       # Design system
        page.js           # Dashboard
        chat/page.js      # Deviation Q&A
        capa/page.js      # CAPA Drafting
        documents/page.js # Document Management
        audit/page.js     # Audit Briefing
```

## GPU Memory Usage (L4 = 24 GB VRAM)

| Service | VRAM |
|---------|------|
| Qwen3-14B Q4_K_M | ~9 GB |
| nomic-embed-text | ~0.5 GB |
| CUDA overhead | ~1 GB |
| **Total** | **~10.5 GB** |
| **Available** | **~13.5 GB (KV cache, batch inference)** |

## Regulatory Compliance

- Full audit trail: every query logged with retrieved documents and LLM response
- ALCOA+ compliant: attributable, legible, contemporaneous, original, accurate
- 21 CFR Part 11 ready: electronic records with access control
- Zero data exfiltration: no external API calls
