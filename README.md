# DocMind.ai — Multi-Modal Hybrid RAG & Deterministic Tabular Intelligence Engine

> **Production-grade, low-latency Document Intelligence platform** combining **1024-dimensional dense vector retrieval** (`BAAI/bge-m3` + Qdrant HNSW), **zero-`eval` deterministic Pandas analytics**, **multi-intent conversational routing**, and **grounded LLM synthesis** (Google Gemini / OpenAI-compatible endpoints) backed by **PostgreSQL / SQLite dual-fallback persistence**.

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19.2-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-6.0-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS v4](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![SQLAlchemy 2.x](https://img.shields.io/badge/SQLAlchemy-2.0_Async-D71F00)](https://www.sqlalchemy.org/)
[![Qdrant](https://img.shields.io/badge/Qdrant-Vector_Engine-FF4F64)](https://qdrant.tech/)
[![Embeddings](https://img.shields.io/badge/Embeddings-BAAI%2Fbge--m3_(1024--D)-FF9D00)](https://huggingface.co/BAAI/bge-m3)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

---

## Table of Contents

1. [System Design Philosophy](#1-system-design-philosophy)
2. [High-Level & Low-Level System Architecture](#2-high-level--low-level-system-architecture)
3. [Document Ingestion Pipeline (Low-Level Architecture)](#3-document-ingestion-pipeline-low-level-architecture)
   - [Ingestion Flowchart & State Machine](#31-ingestion-flowchart--state-machine)
   - [Parser & Chunker Strategy Matrix](#32-parser--chunker-strategy-matrix)
   - [Vector Indexing & HNSW Configuration](#33-vector-indexing--hnsw-configuration)
   - [Cascading Delete & Purge Protocol](#34-cascading-delete--purge-protocol)
4. [Multi-Intent Query Router & Retrieval Pipeline](#4-multi-intent-query-router--retrieval-pipeline)
   - [Intent Classification & Execution Branches](#41-intent-classification--execution-branches)
   - [End-to-End Request Sequence Diagram](#42-end-to-end-request-sequence-diagram)
   - [Hybrid Reranking, Follow-Up Enrichment & Citation Normalization](#43-hybrid-reranking-follow-up-enrichment--citation-normalization)
5. [Deterministic Structured Data Engine (Zero-eval Sandbox)](#5-deterministic-structured-data-engine-zero-eval-sandbox)
6. [Relational Database Schema & ER Model](#6-relational-database-schema--er-model)
7. [Resilient Storage & Connection Fallback Topology](#7-resilient-storage--connection-fallback-topology)
8. [Frontend Architecture (React 19 + TypeScript + Vite)](#8-frontend-architecture-react-19--typescript--vite)
9. [REST API Contract Reference](#9-rest-api-contract-reference)
10. [Low-Level Repository & Module Map](#10-low-level-repository--module-map)
11. [Environment Configuration Reference](#11-environment-configuration-reference)
12. [Local & Containerized Deployment](#12-local--containerized-deployment)
13. [Testing & Verification](#13-testing--verification)
14. [Security & Tenant Isolation](#14-security--tenant-isolation)
15. [Author & License](#15-author--license)

---

## 1. System Design Philosophy

Conventional naive RAG pipelines force every user message—whether `"hi"`, `"summarize this workbook"`, or `"what is the second highest credit limit?"`—through an identical top-K cosine similarity lookup. That approach breaks down on conversational greetings, fails arithmetically on spreadsheets, and drops multi-turn pronoun references.

**DocMind.AI** eliminates those failure modes through four core architectural decisions:

1. **Intent-First Dispatching (`IntentClassifier`)**: Every query is routed into one of five concrete execution strategies (`GREETING`, `GENERAL_KNOWLEDGE`, `DOCUMENT_OVERVIEW`, `STRUCTURED_ANALYSIS`, `SEMANTIC_RAG`) based on lexical intent and the user's active file types.
2. **Declarative Tabular Sandboxing (`SafeDataExecutor`)**: Instead of letting an LLM generate arbitrary Python/Pandas code (`eval`/`exec`), tabular analytics compile into validated Pydantic `StructuredAnalysisPlan` schemas executed strictly through bounded Pandas APIs.
3. **Hybrid Semantic + Lexical Retrieval (`RetrievalService`)**: Dense vector recall (`BAAI/bge-m3`, 1024 dimensions, cosine similarity) is combined with adaptive `0.0`-threshold fallback, follow-up query enrichment, and exact non-stopword lexical boost reranking (`+0.12 * overlap_ratio`).
4. **Zero-Friction Local / Cloud Dual Topology**: Both SQL (`app/db/database.py`) and Qdrant (`app/services/vector_store/qdrant_client.py`) perform fast socket probes at startup—connecting to PostgreSQL/Neon & Qdrant Cloud/Server when available, or falling back seamlessly to persistent local `data/docmind.db` and `data/qdrant_db`.

---

## 2. High-Level & Low-Level System Architecture

```mermaid
flowchart TB
    subgraph ClientLayer["Client Layer (React 19 + Vite @ :3000)"]
        UI["MainApp + ChatPage + Sidebar"]
        Hook["useChat Hook (State & Typewriter UI)"]
        AuthCtx["AuthContext (Local Workspace / JWT)"]
        Axios["apiClient (/api/v1 + Bearer Interceptor)"]
        UI --> Hook
        UI --> AuthCtx
        Hook --> Axios
    end

    subgraph ProxyLayer["Dev Proxy / Edge Gateway"]
        ViteProxy["Vite Dev Server Proxy (/api -> :8000)"]
        NginxEdge["Docker Frontend Container (:3000 -> :80)"]
    end

    Axios -->|"HTTP / JSON / Multipart"| ViteProxy
    ViteProxy --> FastAPIApp

    subgraph BackendCore["FastAPI Async Core (app/main.py @ :8000)"]
        FastAPIApp["create_application() + CORSMiddleware + Exception Handlers"]
        LifeSpan["lifespan(): DB create_all + Qdrant ensure_collection + BGE-M3 Warmup"]
        Deps["deps.py: get_current_user / get_optional_current_user"]
        Routers["api_v1_router: health | auth | documents | chat | conversations"]
        FastAPIApp --- LifeSpan
        FastAPIApp --> Routers
        Routers --> Deps
    end

    subgraph ServiceOrchestration["Domain Services Layer"]
        DocSvc["DocumentService + StorageService"]
        IngSvc["IngestionService"]
        ChatSvc["ChatService"]
        StructSvc["StructuredDataService"]
        RetSvc["RetrievalService"]
        EmbSvc["EmbeddingService (Thread-Safe BGE-M3 Singleton)"]
        LLMSvc["LLMService (AsyncOpenAI + Fallback & Citation Normalizer)"]
    end

    Routers --> DocSvc
    Routers --> IngSvc
    Routers --> ChatSvc
    ChatSvc --> StructSvc
    ChatSvc --> RetSvc
    ChatSvc --> LLMSvc
    IngSvc --> EmbSvc
    RetSvc --> EmbSvc

    subgraph StorageAndCompute["Persistence & External AI Providers"]
        RelDB[("Relational DB\nPostgreSQL (psycopg3) OR SQLite (data/docmind.db)")]
        VecDB[("Vector Store\nQdrant Server/Cloud OR Disk (data/qdrant_db)")]
        DiskFS[("Binary Disk Storage\nstorage/uploads/")]
        ExtLLM["External LLM API\nGemini / OpenAI Compatible Endpoint"]
    end

    DocSvc --> DiskFS
    DocSvc --> RelDB
    IngSvc --> RelDB
    IngSvc --> VecDB
    RetSvc --> VecDB
    StructSvc --> DiskFS
    ChatSvc --> RelDB
    LLMSvc --> ExtLLM
```

### Runtime Lifecycle (`app/main.py`)

When `uvicorn app.main:app` boots, `lifespan()` runs three startup phases before accepting traffic:
1. **Relational Schema Init**: Runs `Base.metadata.create_all` asynchronously via the resolved `AsyncEngine` (`users`, `documents`, `document_chunks`, `conversations`, `messages`, `message_citations`).
2. **Vector Collection Verification**: Invokes `CollectionManager.ensure_collection()` to verify or create the `rag_documents` collection (`size=1024`, `Distance.COSINE`, HNSW `m=16`, `ef_construct=128`) plus 8 payload indexes.
3. **Non-Blocking Embedding Warmup**: Schedules `asyncio.to_thread(EmbeddingService.get_instance)` so the `BAAI/bge-m3` `SentenceTransformer` weights load once into memory in a background worker thread while HTTP readiness probes return immediately.

---

## 3. Document Ingestion Pipeline (Low-Level Architecture)

### 3.1 Ingestion Flowchart & State Machine

```mermaid
flowchart TD
    UploadReq["POST /api/v1/documents/upload\n(Multipart List of UploadFile under key 'files')"] --> Validate["DocumentService:\nCheck ALLOWED_EXTENSIONS & MAX_FILE_SIZE_BYTES (50 MB)"]
    Validate --> SaveDisk["StorageService:\nWrite UUID-prefixed binary to storage/uploads/"]
    SaveDisk --> InsertPending["SQL DB: Insert Document row\nstatus = 'pending', owner = current_user.id"]
    InsertPending --> ProcessReq["POST /api/v1/documents/{document_id}/process"]

    ProcessReq --> SetProc["IngestionService.process_document():\nUpdate Document.status = 'processing'"]
    SetProc --> ResolveParser["ParserFactory.get_parser(file_type)"]
    ResolveParser --> ParseFile["Execute async parser.parse(storage_path)\n-> ParsedDocument (chunks + page_count + file_metadata)"]
    ParseFile --> SelectChunker["ChunkingService.get_chunker_for_file_type(file_type)"]

    SelectChunker -->|".xlsx, .xls, .csv"| TabChunk["TableChunker\nRow-grouped & header-aware chunks"]
    SelectChunker -->|".json"| JsonChunk["JSONChunker\nHierarchy traversal & record chunks"]
    SelectChunker -->|".pdf, .docx, .pptx, .md, .txt"| TxtChunk["TextChunker\nRecursive split (size=512, overlap=64)"]

    TabChunk --> AttachTenant
    JsonChunk --> AttachTenant
    TxtChunk --> AttachTenant

    AttachTenant["Attach metadata['user_id'] = str(doc.user_id)\nAssign unique UUID chunk_id per chunk"] --> EmbedBatch["EmbeddingService.embed_chunk_objects_async()\nasyncio.to_thread -> BGE-M3 batch_size=32, L2 normalize=True"]
    EmbedBatch --> VectorUpsert["VectorUpserter.upsert_embedded_chunks()\nBatch size=100 -> Qdrant PointStruct"]
    VectorUpsert --> SyncChunks["SQL DB: Delete stale DocumentChunk rows for doc.id\nInsert new DocumentChunk rows linked by qdrant_point_id"]
    SyncChunks --> CompleteDoc["Update Document.status = 'completed'\nReturn DocumentProcessResponse"]

    ParseFile -.->|"On Exception"| FailState["Rollback / Catch -> Document.status = 'failed'\nPersist error in file_metadata"]
    EmbedBatch -.->|"On Exception"| FailState
```

### 3.2 Parser & Chunker Strategy Matrix

Every supported extension in `Settings.ALLOWED_EXTENSIONS` resolves dynamically via `ParserFactory._PARSER_REGISTRY`:

| Extension(s) | Parser Class | Extraction Library | Chunker Strategy | Structural Metadata Preserved |
| :--- | :--- | :--- | :--- | :--- |
| `.pdf` | `PDFParser` | `pymupdf` (`fitz`) | `TextChunker` | `page`, `filename`, `file_type`, `sub_chunk_index` |
| `.docx` | `DOCXParser` | `python-docx` | `TextChunker` | Paragraphs, headings, tables, `filename` |
| `.xlsx`, `.xls` | `ExcelParser` | `pandas`, `openpyxl`, `xlrd` | `TableChunker` | `sheet`, `row`, column headers, `filename` |
| `.csv` | `CSVParser` | `pandas` | `TableChunker` | `row`, column headers, data types, `filename` |
| `.pptx` | `PPTXParser` | `python-pptx` | `TextChunker` | `slide`, speaker notes, `filename` |
| `.json` | `JSONParser` | `json` (stdlib) | `JSONChunker` | Key hierarchy path, record indices, `filename` |
| `.md`, `.markdown` | `MarkdownParser` | Custom / `beautifulsoup4` | `TextChunker` | Section headings, `filename` |
| `.txt` | `TXTParser` | UTF-8 / fallback text I/O | `TextChunker` | Paragraph boundaries, `filename` |

#### Recursive Splitter Mechanics (`app/services/chunking/text_chunker.py`)
`TextChunker` splits long extracted blocks recursively using a prioritized separator hierarchy:
```python
SEPARATORS = ["\n\n", "\n", ". ", "! ", "? ", "; ", ", ", " ", ""]
```
- Atomic blocks `<= DEFAULT_CHUNK_SIZE` (`512` chars) remain intact without artificial splitting.
- Oversized blocks retain a sliding tail overlap of `DEFAULT_CHUNK_OVERLAP` (`64` chars) across consecutive `sub_chunk_index` slices so sentence boundary semantics survive chunking.

### 3.3 Vector Indexing & HNSW Configuration

`CollectionManager` (`app/services/vector_store/collection.py`) configures the Qdrant collection `rag_documents` with:
- **Vector Dimensions**: `1024` (`BAAI/bge-m3` output dimension)
- **Distance Metric**: `Distance.COSINE` (with L2-normalized embeddings)
- **HNSW Graph Parameters**: `m = 16`, `ef_construct = 128`, `full_scan_threshold = 10000`
- **Pre-built Qdrant Payload Indexes** (for low-latency filtered ANN search):

| Payload Field | Qdrant Schema Type | Usage |
| :--- | :--- | :--- |
| `user_id` | `KEYWORD` | Strict multi-tenant isolation in `Filter(must=[...])` |
| `document_id` | `KEYWORD` | Active context filtering (`selectedDocIds`) & vector purge |
| `file_type` | `KEYWORD` | File-type scoped retrieval |
| `filename` | `KEYWORD` | Source display & exact filename matching |
| `page` | `INTEGER` | PDF page traceability |
| `sheet` | `KEYWORD` | Excel worksheet attribution |
| `row` | `INTEGER` | Tabular row attribution |
| `slide` | `INTEGER` | PowerPoint slide attribution |

### 3.4 Cascading Delete & Purge Protocol

Calling `DELETE /api/v1/documents/{document_id}` (`app/api/v1/documents.py`) executes a deterministic 3-store cleanup guarded by `doc.user_id != current_user.id`:
1. **Filesystem Purge**: `StorageService.delete_file(doc.storage_path)` deletes the uploaded binary from `storage/uploads/`.
2. **Vector Purge**: `VectorStoreService().delete_document_vectors(str(document_id))` deletes all matching point payloads in Qdrant (`rag_documents`).
3. **Relational Cascade**: `document_repo.delete(doc)` removes the `Document` row, cascading automatically (`all, delete-orphan` / `ON DELETE CASCADE`) to `document_chunks`, while setting `message_citations.document_id = NULL` (`ON DELETE SET NULL`) so historical chat messages remain readable.

---

## 4. Multi-Intent Query Router & Retrieval Pipeline

### 4.1 Intent Classification & Execution Branches

`IntentClassifier.classify(question, available_file_types)` inspects normalized query regex patterns (`GREETING_PATTERNS`, `GENERAL_KNOWLEDGE_PATTERNS`, `OVERVIEW_PATTERNS`, `STRUCTURED_TRIGGER_PATTERNS`) and checks whether completed tabular files (`.xlsx`, `.xls`, `.csv`) exist for the user:

```mermaid
flowchart TD
    Query["Incoming ChatRequest\n(question, conversation_id, document_ids, top_k)"] --> LoadDocs["Load User's Completed Documents\nPartition into tabular_docs vs non_tabular_docs"]
    LoadDocs --> Classifier{"IntentClassifier.classify()"}

    Classifier -->|"Matches GREETING_PATTERNS or\nGENERAL_KNOWLEDGE_PATTERNS\n(and no explicit document_ids)"| BranchA["Branch A: Direct Conversational LLM\nretrieved_context = '', chunks = []"]

    Classifier -->|"Matches OVERVIEW_PATTERNS\nand active_docs not empty"| BranchB["Branch B: Document Overview\nTabular: StructuredDataService.analyze_file\nNon-Tabular: RetrievalService.retrieve_overview\n(Qdrant scroll_chunks limit >= 16)"]

    Classifier -->|"Matches STRUCTURED_TRIGGER_PATTERNS\nand has tabular_docs (.csv/.xlsx/.xls)"| BranchC["Branch C: Deterministic Structured Analysis\n1. Run SafeDataExecutor per tabular_doc\n2. Hybrid Fallback: if non_tabular_docs exist\n   or result empty -> RetrievalService.retrieve()"]

    Classifier -->|"Default / Qualitative Question"| BranchD["Branch D: Semantic Document RAG\n1. _build_retrieval_query(question, history)\n2. Embed query (BGE-M3 1024-D)\n3. Qdrant ANN Search + Adaptive 0.0 Fallback\n4. Lexical Boost Rerank & Deduplication"]

    BranchA --> Synth["LLMService.generate_answer()\n+ _normalize_citation_tags()"]
    BranchB --> Synth
    BranchC --> Synth
    BranchD --> Synth

    Synth --> NotFoundCheck{"Starts with\n'I could not find this\ninformation in the provided document'?"}
    NotFoundCheck -->|"Yes"| ClearSources["sources = []\nPersist assistant Message only"]
    NotFoundCheck -->|"No"| BuildSources["Deduplicate ChatSourceItem by\n(doc_id, filename, page, sheet, row, slide)\nKeep highest score; persist MessageCitation rows"]
```

### 4.2 End-to-End Request Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor User as Client Browser (:3000)
    participant API as FastAPI /api/v1/chat
    participant Chat as ChatService
    participant DB as SQL DB (PostgreSQL / SQLite)
    participant Struct as StructuredDataService
    participant Ret as RetrievalService
    participant Qdrant as Qdrant Vector Store
    participant LLM as LLMService (Gemini / OpenAI)

    User->>API: POST /api/v1/chat {question, conversation_id, document_ids}
    API->>Chat: chat(request, user_id)
    Chat->>DB: Resolve User & Conversation; load prior Messages
    Chat->>DB: Persist user Message (role='user')
    Chat->>DB: Query completed Documents (filtered by user_id & document_ids)
    Chat->>Chat: IntentClassifier.classify(question, available_file_types)

    alt Branch C: STRUCTURED_ANALYSIS
        Chat->>Struct: analyze_file(storage_path, question, history)
        Struct->>Struct: QueryPlanner -> SafeDataExecutor (Pandas API)
        Struct-->>Chat: Exact Markdown summary & stats (score=1.0)
    else Branch D: SEMANTIC_RAG
        Chat->>Chat: _build_retrieval_query(question, history)
        Chat->>Ret: retrieve(query, top_k=8, threshold=0.32, user_id)
        Ret->>Ret: EmbeddingService.embed_query_async (BGE-M3)
        Ret->>Qdrant: query_points(limit=max(k*2, 12), filter=user_id+doc_ids)
        alt Zero hits >= 0.32
            Ret->>Qdrant: Adaptive fallback search (score_threshold=0.0)
        end
        Qdrant-->>Ret: Candidate ScoredPoints
        Ret->>Ret: _rerank_and_deduplicate (+0.12 lexical boost)
        Ret-->>Chat: RetrievedChunks + === DOCUMENT CONTEXT ===
    end

    Chat->>LLM: generate_answer(question, context, chunks, history)
    LLM->>LLM: Inject SYSTEM_PROMPT grounding rules
    LLM->>LLM: Call AsyncOpenAI (retry / Gemini model fallback on 503)
    LLM->>LLM: _normalize_citation_tags() -> "Source - (filename)"
    LLM-->>Chat: Generated answer + token_count

    Chat->>DB: Persist assistant Message & deduplicated MessageCitations
    Chat-->>API: ChatResponse {conversation_id, answer, sources}
    API-->>User: 200 OK JSON -> Typewriter render + SourceCitations
```

### 4.3 Hybrid Reranking, Follow-Up Enrichment & Citation Normalization

1. **Follow-Up Query Enrichment (`ChatService._build_retrieval_query`)**:
   - If the user message is `<= 7` words OR contains pronouns (`it`, `its`, `he`, `his`, `she`, `they`, `that`, `this`, `more`, `else`), the prior user question from conversation history is prepended (`f"{last_user_q} {clean_q}"[:500]`) before BGE-M3 vectorization.
2. **Candidate Over-Fetching & Adaptive Threshold (`RetrievalService.retrieve`)**:
   - Fetches `candidate_limit = max(k * 2, 12)` vectors at `DEFAULT_SIMILARITY_THRESHOLD = 0.32`.
   - If no vectors pass `0.32`, triggers an adaptive fallback scan with `score_threshold = 0.0` so summary or broad conceptual queries never return blank context unnecessarily.
3. **Hybrid Lexical Reranking (`_rerank_and_deduplicate`)**:
   - Extracts non-stopword tokens `[a-zA-Z0-9_.-]{2,}`, computes overlap against `"{filename} {normalized_text}"`, and applies:
     $$\text{combined\_score} = \min\left(1.0,\ \text{cosine\_score} + 0.12 \times \frac{\text{matched\_keywords}}{\text{total\_keywords}}\right)$$
   - Deduplicates identical normalized chunk strings before slicing top-`k` (`DEFAULT_TOP_K = 8`).
4. **Grounded Citation Formatting (`LLMService`)**:
   - Enforces `SYSTEM_PROMPT` rules requiring exact `Source - (<filename>)` attribution for document-backed claims, forbidding bracketed page tags like `[filename | Page 1]`, and suppressing `Source - (...)` on greetings or missing-information responses (`"I could not find this information in the provided document."`).
   - Runs `_normalize_citation_tags()` regex post-processing over model outputs to guarantee uniform `Source - (<filename>)` formatting even if an upstream model emits legacy bracket syntax.
5. **Resilient LLM Fallback (`LLMService`)**:
   - Configures temperature `0.1` and `max_tokens = 4096`. For Gemini OpenAI-compatible endpoints, cycles safely across fallback models on transient `503` / empty-response faults and never silently masks authentication (`401`/`403`) or invalid-request errors.

---

## 5. Deterministic Structured Data Engine (Zero-`eval` Sandbox)

Located under `app/services/structured_analysis/`, tabular files (`.csv`, `.xlsx`, `.xls`) bypass arbitrary code generation completely:

```mermaid
flowchart LR
    Q["Natural Language Query +\nConversation History"] --> Planner["QueryPlanner"]
    Planner -->|"Deterministic regex & column matching"| HeuristicPlan["plan_heuristically()"]
    HeuristicPlan -->|"No target column found for\nTOP_N or AGGREGATION?"| SchemaCheck["SchemaInspector.inspect_file()\n+ plan_with_llm()"]
    HeuristicPlan -->|"Target resolved"| PlanModel
    SchemaCheck --> PlanModel

    PlanModel["Validated Pydantic Schema:\nStructuredAnalysisPlan"] --> Executor["SafeDataExecutor.execute_plan(df, plan)"]

    subgraph SafePandasAPI["SafeDataExecutor Controlled Operations"]
        Filt["_apply_filters(FilterClause)\neq | neq | gt | gte | lt | lte | contains | starts_with | in"]
        Ops{"AnalysisOperation"}
        Agg["AGGREGATION\nsum | mean | count | min | max | median | nunique | describe"]
        TopN["TOP_N\nsort_values(sort_column) + iloc[offset : offset+limit]"]
        Grp["GROUP_BY\ndf.groupby(group_by_column).agg(func)"]
        Disp["FILTER_AND_DISPLAY\nBounded row slice (.head(limit))"]
        Sum["SUMMARY\nShape, dtypes, nulls, sample rows"]

        Filt --> Ops
        Ops --> Agg
        Ops --> TopN
        Ops --> Grp
        Ops --> Disp
        Ops --> Sum
    end

    Executor --> Filt
    SafePandasAPI --> Result["StructuredAnalysisResult\n(Exact figures + Markdown table + row_count)"]
```

Notice how **`offset` + `limit`** inside `StructuredAnalysisPlan` directly handles ordinal follow-up queries such as *"What about the second highest?"* (`offset=1, limit=1`) without ambiguity or LLM hallucination.

---

## 6. Relational Database Schema & ER Model

Defined via SQLAlchemy 2.0 declarative models (`app/models/user.py`, `app/models/document.py`, `app/models/conversation.py`) using dialect-adaptive `UUID_TYPE` (`PG_UUID` on PostgreSQL / `Uuid` on SQLite) and `JSON_TYPE` (`JSONB` on PostgreSQL / `JSON` on SQLite):

```mermaid
erDiagram
    USERS ||--o{ DOCUMENTS : "owns (CASCADE)"
    USERS ||--o{ CONVERSATIONS : "owns (CASCADE)"
    DOCUMENTS ||--o{ DOCUMENT_CHUNKS : "splits into (CASCADE)"
    DOCUMENTS ||--o{ MESSAGE_CITATIONS : "referenced by (SET NULL)"
    DOCUMENT_CHUNKS ||--o{ MESSAGE_CITATIONS : "referenced by (SET NULL)"
    CONVERSATIONS ||--o{ MESSAGES : "contains (CASCADE)"
    MESSAGES ||--o{ MESSAGE_CITATIONS : "attributes (CASCADE)"

    USERS {
        uuid id PK
        string email UK "indexed"
        string hashed_password
        string full_name
        boolean is_active
        boolean is_superuser
        datetime created_at
        datetime updated_at
    }

    DOCUMENTS {
        uuid id PK
        uuid user_id FK "indexed"
        string filename UK "UUID-prefixed disk filename"
        string original_filename
        enum file_type "pdf|docx|xlsx|xls|csv|txt|json|md|pptx|other"
        string mime_type
        bigint file_size
        string storage_path
        enum status "pending|processing|completed|failed"
        int page_count "pages / slides / sheets"
        json file_metadata "JSONB / JSON"
        datetime created_at
        datetime updated_at
    }

    DOCUMENT_CHUNKS {
        uuid id PK
        uuid document_id FK "indexed"
        int chunk_index "ix_chunks_doc_index"
        uuid qdrant_point_id UK "1:1 sync with Qdrant"
        text content
        int token_count
        json chunk_metadata "page, sheet, row, slide, user_id"
        datetime created_at
        datetime updated_at
    }

    CONVERSATIONS {
        uuid id PK
        uuid user_id FK "ix_conversations_user_created"
        string title
        datetime created_at
        datetime updated_at
    }

    MESSAGES {
        uuid id PK
        uuid conversation_id FK "ix_messages_conv_created"
        enum role "user|assistant|system"
        text content
        int token_count
        datetime created_at
        datetime updated_at
    }

    MESSAGE_CITATIONS {
        uuid id PK
        uuid message_id FK "indexed"
        uuid document_id FK "nullable, SET NULL"
        uuid chunk_id FK "nullable, SET NULL"
        float similarity_score
        text cited_text_snippet
        datetime created_at
        datetime updated_at
    }
```

### Composite Indexes for Query Performance
- `ix_documents_user_status` on `(user_id, status)` — accelerates active workspace document lookup in `ChatService`.
- `ix_documents_user_file_type` on `(user_id, file_type)` — accelerates filtered listing queries.
- `ix_chunks_doc_index` on `(document_id, chunk_index)` — preserves ordered chunk reassembly.
- `ix_conversations_user_created` on `(user_id, created_at)` — speeds up thread sidebar sorting.
- `ix_messages_conv_created` on `(conversation_id, created_at)` — loads chronological chat turns.

---

## 7. Resilient Storage & Connection Fallback Topology

Both relational persistence and vector search implement deterministic multi-tier connection resolution without requiring manual flag flips between cloud production and zero-dependency local development:

```mermaid
flowchart LR
    subgraph SQLResolution["SQL Engine Resolution (app/db/database.py)"]
        S1["settings.async_database_url\nNormalizes postgres:// / asyncpg:// -> postgresql+psycopg://"]
        S2{"Target Host Reachable?\nTCP Socket Probe\n(0.3s local / 1.5s dev remote)"}
        S3["Async PostgreSQL Pool\npool_size=10, max_overflow=20\npre_ping=True, recycle=3600s"]
        S4["Local SQLite Fallback\nsqlite+aiosqlite:///data/docmind.db"]
        S1 --> S2
        S2 -->|"Online"| S3
        S2 -->|"Unreachable in local/dev"| S4
    end

    subgraph QdrantResolution["Qdrant Client Resolution (app/services/vector_store/qdrant_client.py)"]
        Q1{"settings.QDRANT_URL\nconfigured?"}
        Q2["Connect Remote / Qdrant Cloud\nurl + optional QDRANT_API_KEY"]
        Q3{"TCP Probe QDRANT_HOST:QDRANT_PORT\n(localhost:6333, 0.3s)"}
        Q4["Connect Qdrant Docker / Server"]
        Q5["Persistent Disk Fallback\nAsyncQdrantClient(path='data/qdrant_db')"]
        Q1 -->|"Yes"| Q2
        Q1 -->|"No"| Q3
        Q3 -->|"Online"| Q4
        Q3 -->|"Offline"| Q5
    end
```

> **Note on Concurrent Qdrant Disk Access**: When Qdrant runs in embedded local disk mode (`data/qdrant_db`), Qdrant holds an exclusive `portalocker` file lock on the storage folder. Only one OS process may open `data/qdrant_db` at a time (e.g., stop the live FastAPI server before running pytest integration tests that open `data/qdrant_db`, or run a dedicated Qdrant server container on port `6333`).

---

## 8. Frontend Architecture (React 19 + TypeScript + Vite)

```mermaid
flowchart TD
    AuthProvider["AuthProvider (context/AuthContext.tsx)\nLoads stored JWT or defaults to local workspace user"] --> MainApp["MainApp (App.tsx)\nselect-text enabled globally across workspace"]

    MainApp --> Navbar["Navbar.tsx\nModel/Engine capsules + documentCount + Upload trigger"]
    MainApp --> Sidebar["Sidebar.tsx\nActive Context doc toggles + Delete doc action\nRecent Threads list (select / rename / delete)"]
    MainApp --> ChatPage["ChatPage.tsx\nEmpty state welcome OR message timeline"]
    MainApp --> UploadModal["FileUploadModal.tsx\nDocumentUploader + multi-stage progress"]

    ChatPage --> UseChat["useChat Hook (hooks/useChat.ts)"]
    UseChat -->|"axios -> /api/v1/*"| ApiClient["api.ts (Bearer Token Interceptor)"]

    ChatPage --> ChatMessage["ChatMessage.tsx\nTypewriter animation (15ms tick, click-to-skip)\nCopy button + Retry button"]
    ChatMessage --> MD["MarkdownRenderer.tsx\nreact-markdown + remark-gfm"]
    ChatMessage --> Citations["SourceCitations.tsx\nFilename, sheet, row, page, slide, score% pills"]
    ChatPage --> ChatInput["ChatInput.tsx\n+ Quick upload trigger + Persistent focus bar"]

    Navbar -.->|"SVG Icons"| IconifyCDN["Iconify Internet CDN (<iconify-icon> via CdnIcon.tsx & fileIcon.tsx)"]
    ChatMessage -.-> IconifyCDN
    Sidebar -.-> IconifyCDN
```

### Frontend Engineering Highlights
- **Zero Auth Friction in Local Workspace**: `AuthContext.tsx` initializes a seamless workspace session automatically (`DEFAULT_USER`) while preserving JWT `Authorization: Bearer <token>` injection in `api.ts` for multi-tenant deployments.
- **Progressive Typewriter Rendering (`ChatMessage.tsx`)**: Assistant replies reveal smoothly via dynamic `1-6` char ticks every `15ms` (clicking the message skips directly to full completion), paired with GitHub-Flavored Markdown tables/code via `react-markdown` + `remark-gfm`.
- **Everywhere Copyable Text**: Root workspace uses `select-text`, plus per-message one-click clipboard copy buttons.
- **CDN Vector Iconography (`CdnIcon.tsx`, `fileIcon.tsx`)**: Renders file-type and status vector icons directly from `api.iconify.design` via `<iconify-icon>`.

---

## 9. REST API Contract Reference

All routes are versioned under `API_V1_STR` (`/api/v1`) except the root readiness probe:

| Method | Endpoint | Auth Dependency | Request / Query Inputs | Success Response | Purpose |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | — | `200 OK` (`HealthResponse`) | Root application health check |
| `GET` | `/api/v1/health` | Public | — | `200 OK` (`HealthResponse`) | Versioned API health check |
| `POST` | `/api/v1/auth/register` | Public | `UserRegisterRequest` | `201 Created` (`TokenResponse`) | Create tenant user with hashed password & issue JWT |
| `POST` | `/api/v1/auth/login` | Public | `UserLoginRequest` | `200 OK` (`TokenResponse`) | Authenticate credentials & issue JWT |
| `GET` | `/api/v1/auth/me` | `get_current_user` (Strict JWT) | `Authorization: Bearer` | `200 OK` (`UserResponse`) | Return authenticated user profile |
| `POST` | `/api/v1/documents/upload` | `get_optional_current_user` | Multipart `files` (`List[UploadFile]`) | `201 Created` (`DocumentUploadResponse` \| List) | Validate & store binary, register `pending` doc |
| `POST` | `/api/v1/documents/{document_id}/process` | Public / Path UUID | `document_id` (UUID) | `200 OK` (`DocumentProcessResponse`) | Parse, chunk, BGE-M3 embed, Qdrant upsert & SQL sync |
| `GET` | `/api/v1/documents` | `get_optional_current_user` | `status`, `file_type`, `skip`, `limit` | `200 OK` (`List[DocumentDetailResponse]`) | List user's documents with metadata |
| `GET` | `/api/v1/documents/{document_id}` | `get_optional_current_user` | `document_id` (UUID) | `200 OK` (`DocumentDetailResponse`) | Fetch document details scoped to owner |
| `DELETE` | `/api/v1/documents/{document_id}` | `get_optional_current_user` | `document_id` (UUID) | `204 No Content` | Purge file on disk, Qdrant vectors, and SQL records |
| `POST` | `/api/v1/chat` | `get_optional_current_user` | `ChatRequest` (`question`, `conversation_id`, `document_ids`, `top_k`) | `200 OK` (`ChatResponse`) | Execute intent routing, RAG/Pandas, LLM & citation persistence |
| `POST` | `/api/v1/conversations` | `get_optional_current_user` | `ConversationCreate` | `201 Created` (`ConversationSummary`) | Create new conversation thread |
| `GET` | `/api/v1/conversations` | `get_optional_current_user` | `limit`, `skip` | `200 OK` (`List[ConversationSummary]`) | List user threads ordered by `updated_at` desc |
| `GET` | `/api/v1/conversations/{conversation_id}` | `get_optional_current_user` | `conversation_id` (UUID) | `200 OK` (`ConversationDetail`) | Load thread messages & persisted citations |
| `PATCH` | `/api/v1/conversations/{conversation_id}` | `get_optional_current_user` | `ConversationUpdate` | `200 OK` (`ConversationSummary`) | Rename conversation thread |
| `DELETE` | `/api/v1/conversations/{conversation_id}` | `get_optional_current_user` | `conversation_id` (UUID) | `204 No Content` | Delete thread (cascades messages & citations) |

---

## 10. Low-Level Repository & Module Map

```text
DocMind AI/
├── app/                                  # Active FastAPI backend package
│   ├── main.py                           # App factory, CORS, lifespan warmup, routers
│   ├── config/settings.py                # Pydantic BaseSettings & DB URL normalization
│   ├── core/                             # Exceptions, logging setup, JWT & password security
│   ├── db/                               # Async SQLAlchemy engine, session, Base & mixins
│   ├── models/                           # User, Document, DocumentChunk, Conversation, Message, MessageCitation
│   ├── repositories/                     # Async data access abstractions (DocumentRepository)
│   ├── schemas/                          # Pydantic v2 request/response DTO contracts
│   ├── api/
│   │   ├── deps.py                       # get_current_user & get_optional_current_user
│   │   └── v1/                           # auth.py, chat.py, conversations.py, documents.py, health.py, router.py
│   ├── utils/                            # Formatters, sanitizers, string/time helpers
│   └── services/
│       ├── ingestion_service.py          # End-to-end Parse -> Chunk -> Embed -> Qdrant -> SQL pipeline
│       ├── document_service.py           # Upload validation & repository coordination
│       ├── storage_service.py            # Disk binary I/O under storage/uploads/
│       ├── embedding_service.py          # Thread-safe BAAI/bge-m3 singleton & async batch encoder
│       ├── retrieval_service.py          # Vector search, adaptive threshold & lexical reranking
│       ├── chat_service.py               # Multi-intent orchestration, follow-up enrichment & citations
│       ├── llm_service.py                # Grounded prompting, 503 fallback & Source - (file) normalizer
│       ├── conversation_service.py       # Thread CRUD & message hydration
│       ├── parsers/                      # factory.py + pdf, docx, excel, csv, pptx, json, markdown, txt parsers
│       ├── chunking/                     # service.py + text_chunker, table_chunker, json_chunker
│       ├── vector_store/                 # qdrant_client, collection, upsert, search, delete
│       └── structured_analysis/          # classifier, schema_inspector, planner, executor, models, service
├── frontend/                             # React 19 + TypeScript + Vite + Tailwind v4 SPA
│   ├── vite.config.ts                    # Port 3000 + /api -> http://localhost:8000 proxy
│   ├── Dockerfile                        # Production nginx bundle
│   └── src/
│       ├── App.tsx                       # Root workspace shell & state wiring
│       ├── context/AuthContext.tsx       # Workspace/JWT auth state provider
│       ├── hooks/useChat.ts              # Conversation & chat lifecycle hook
│       ├── pages/                        # ChatPage.tsx, DocumentsPage.tsx
│       ├── components/                   # Navbar, Sidebar, ChatMessage, ChatInput, FileUploadModal,
│       │                                 # DocumentUploader, SourceCitations, SourceDrawer, MarkdownRenderer,
│       │                                 # CdnIcon, DocumentProcessingAnimation
│       ├── services/                     # api.ts, authService, chatService, conversationService, documentService
│       ├── utils/                        # fileIcon.tsx (Iconify CDN map), formatters.ts
│       └── tests/                        # Vitest + React Testing Library specs
├── backend/tests/                        # Core backend unit & integration test suite
├── tests/                                # Root integration & conversational RAG tests
├── migrations/                           # Alembic schema migration scripts (PostgreSQL)
├── documents/                            # Sample datasets (company_policy.md, sample_customers.json, sample_sales.csv)
├── data/                                 # Local persistent fallbacks (docmind.db, qdrant_db/)
├── storage/uploads/                      # Uploaded raw document binaries
├── run.py                                # One-command concurrent Backend + Frontend launcher
├── start.sh                              # Shell startup wrapper
├── docker-compose.yml                    # Full stack: Postgres 16 + Qdrant v1.12.1 + Backend + Frontend
├── Dockerfile                            # Python 3.11-slim backend image
├── requirements.txt                      # Python backend & ML/parser dependencies
├── alembic.ini                           # Alembic configuration
└── TESTING_STRATEGY.md                   # Detailed verification & QA plan
```

---

## 11. Environment Configuration Reference

Configure `.env` in the repository root (starting from `.env.example`):

| Variable | Default | Required | Architectural Role |
| :--- | :--- | :--- | :--- |
| `APP_NAME` | `DocMind.AI` | No | FastAPI OpenAPI title & startup logs |
| `APP_ENV` | `development` | No | Controls fallback tolerance (`development` enables remote unreachable Postgres fallback to SQLite) |
| `DEBUG` | `true` | No | Enables `/docs`, `/redoc`, and `/openapi.json` |
| `API_V1_STR` | `/api/v1` | No | API route prefix |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | No | Uvicorn bind interface and port |
| `ALLOWED_ORIGINS` | `http://localhost:3000,...` | No | CORS allowlist (comma-separated string or JSON list) |
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres_password@localhost:5432/rag_chatbot_db` | Recommended | Pooled async database DSN (automatically normalized to `postgresql+psycopg://`) |
| `DATABASE_URL_UNPOOLED` | `None` | Optional | Direct PostgreSQL DSN for Alembic migrations (`sync_database_url` / `migration_database_url`) |
| `QDRANT_URL` | `""` | Optional | Full Qdrant Cloud endpoint URL (takes highest precedence) |
| `QDRANT_HOST` / `QDRANT_PORT` | `localhost` / `6333` | No | Self-hosted Qdrant TCP endpoint; falls back to `data/qdrant_db` when offline |
| `QDRANT_API_KEY` | `""` | If Cloud | Bearer key for managed Qdrant Cloud |
| `QDRANT_COLLECTION` | `rag_documents` | No | Target Qdrant collection name |
| `OPENAI_API_KEY` | `""` | **Yes** | API key for Gemini (via OpenAI compatibility) or OpenAI |
| `OPENAI_BASE_URL` | `None` | For Gemini | e.g. `https://generativelanguage.googleapis.com/v1beta/openai/` |
| `LLM_MODEL` | `gpt-4o` | Recommended | Model identifier (e.g. `gemini-3-flash-preview` / `gpt-4o`) |
| `LLM_TEMPERATURE` | `0.1` | No | Low-temperature grounded synthesis |
| `LLM_MAX_TOKENS` | `4096` | No | Maximum completion token budget |
| `EMBEDDING_MODEL` | `BAAI/bge-m3` | No | HuggingFace SentenceTransformer model |
| `EMBEDDING_DEVICE` | `cpu` | No | `cpu`, `cuda`, `mps`, or `auto` |
| `EMBEDDING_BATCH_SIZE` | `32` | No | Chunk encoding batch size |
| `EMBEDDING_DIMENSION` | `1024` | No | Vector width matching Qdrant collection |
| `DEFAULT_CHUNK_SIZE` | `512` | No | Max character budget per text chunk |
| `DEFAULT_CHUNK_OVERLAP` | `64` | No | Sliding window overlap between consecutive sub-chunks |
| `DEFAULT_TOP_K` | `8` | No | Final retrieved chunks injected into LLM prompt |
| `DEFAULT_SIMILARITY_THRESHOLD` | `0.32` | No | Primary cosine similarity cutoff before adaptive `0.0` fallback |
| `MAX_FILE_SIZE_BYTES` | `52428800` | No | Upload limit (50 MB) |
| `SECRET_KEY` | *(dev placeholder)* | Production | JWT signing secret (use >= 32 random chars in production) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | No | JWT lifetime (24 hours) |

---

## 12. Local & Containerized Deployment

### Option A: One-Command Local Development (`run.py`)
Starts FastAPI (`http://localhost:8000`) and Vite (`http://localhost:3000`) concurrently with unified colored logs and zero external DB setup required (auto-uses `data/docmind.db` and `data/qdrant_db` when Postgres/Qdrant daemons aren't running):

```bash
# 1. Configure environment
cp .env.example .env
# Add your OPENAI_API_KEY (and OPENAI_BASE_URL / LLM_MODEL if using Gemini)

# 2. Backend virtual environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Frontend dependencies
npm --prefix frontend install

# 4. Launch full stack
./.venv/bin/python run.py
```

### Option B: Docker Compose (PostgreSQL 16 + Qdrant v1.12.1 + Backend + Frontend)

```bash
cp .env.example .env
# Set OPENAI_API_KEY in .env
docker-compose up --build
```

Services exposed by `docker-compose.yml`:
- **Frontend UI**: [http://localhost:3000](http://localhost:3000)
- **FastAPI Backend**: [http://localhost:8000](http://localhost:8000)
- **Swagger / OpenAPI Docs**: [http://localhost:8000/docs](http://localhost:8000/docs) (when `DEBUG=true`)
- **Qdrant Dashboard**: [http://localhost:6333/dashboard](http://localhost:6333/dashboard)
- **PostgreSQL 16**: `localhost:5432` (`rag_chatbot_db`)

### Option C: Manual Separate Processes & Alembic Migrations

```bash
# Apply PostgreSQL migrations (optional when running against PostgreSQL)
./.venv/bin/alembic upgrade head

# Terminal 1: Backend API
./.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Frontend Dev Server (proxies /api -> localhost:8000)
npm --prefix frontend run dev
```

---

## 13. Testing & Verification

### Backend Unit Tests (`pytest`)
Run the isolated core unit suites (safe to run alongside a live local server):
```bash
./.venv/bin/pytest \
  backend/tests/test_chunking.py \
  backend/tests/test_parsers.py \
  backend/tests/test_structured_analysis.py \
  backend/tests/test_llm_service.py \
  backend/tests/test_mocked_llm_and_embeddings.py -v
```
- Verified output: **29 passed** covering multi-format parsing, metadata-preserving chunking, intent routing, deterministic Pandas execution, Gemini fallback/citation normalization, and mocked RAG/embedding flows.

To run the full test suite (including `test_vector_store.py`, `test_retrieval_service.py`, `test_chat_endpoint.py`, and `tests/`), stop any running backend process using `data/qdrant_db` first (or point Qdrant to Docker port `6333`):
```bash
./.venv/bin/pytest backend/tests/ tests/ -v
```

### Frontend Unit Tests (`vitest`)
```bash
npm --prefix frontend run test
```
- Verified output: **5 test files / 12 passed** (`SourceCitations.test.tsx`, `ChatMessage.test.tsx`, `DocumentUploader.test.tsx`, `Sidebar.test.tsx`, `ErrorStates.test.tsx`).

See [TESTING_STRATEGY.md](TESTING_STRATEGY.md) for the broader testing specification.

---

## 14. Security & Tenant Isolation

- **Multi-Tenant Query Scoping**: All database document/conversation lookups filter strictly by `user_id`, and Qdrant semantic queries apply a mandatory `FieldCondition(key="user_id", match=MatchValue(value=str(user_id)))` filter.
- **No Arbitrary Code Execution**: Tabular queries never invoke Python `eval()`, `exec()`, or LLM-synthesized code strings; `SafeDataExecutor` maps `StructuredAnalysisPlan` enums directly to parameterized Pandas transformations.
- **Strict Grounding Guardrails**: When document context is missing or irrelevant, `LLMService` replies `"I could not find this information in the provided document."` and `ChatService` clears `sources` so ungrounded source badges are never displayed.
- **Upload Validation**: Enforces extension allowlisting (`ALLOWED_EXTENSIONS`) and `MAX_FILE_SIZE_BYTES` (`50 MB`) with UUID-prefixed filenames isolating raw disk writes in `storage/uploads/`.

---

## 15. Author & License

**Piyush Landge**
- GitHub: [@piyushlandge04](https://github.com/piyushlandge04)
- Repository: [DocMind.ai](https://github.com/piyushlandge04/DocMind.ai)

This project is licensed under the MIT License.
