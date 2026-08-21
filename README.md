# DocMind.AI 🧠📄

> **Production-Ready AI Document Intelligence Assistant** powered by dense vector embeddings (BAAI/bge-m3), Qdrant vector retrieval, safe deterministic Pandas structured data analytics, and conversational Large Language Models (Gemini / OpenAI).

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19+-61DAFB?logo=react)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-3178C6?logo=typescript)](https://www.typescriptlang.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-336791?logo=postgresql)](https://www.postgresql.org/)
[![Qdrant](https://img.shields.io/badge/Qdrant-Vector_DB-FF4F64?logo=qdrant)](https://qdrant.tech/)
[![BGE-M3](https://img.shields.io/badge/Embeddings-BAAI%2Fbge--m3-orange)](https://huggingface.co/BAAI/bge-m3)
[![Tests](https://img.shields.io/badge/Tests-76%20Passed-brightgreen)](TESTING_STRATEGY.md)

---

## 🌟 Overview

**DocMind.AI** is an enterprise-grade document intelligence platform that allows users to upload documents and tabular datasets and converse with their content naturally and accurately.

Unlike traditional RAG systems that force every prompt into vector search and return robotic boilerplate templates, **DocMind.AI** uses an **Intelligent Multi-Intent Router**:
- **Casual Conversations & Greetings**: Answered warmly and naturally without forced vector search.
- **General Knowledge**: Answered directly without disclaimers.
- **Document Overviews**: Detailed structural profiles of uploaded datasets (schema, rows, columns, types, sample records).
- **Tabular Data Calculations**: Deterministic Pandas execution for exact sums, averages, min/max, top-N, offset rankings, and filters with **zero arbitrary eval/exec risk**.
- **Semantic Document RAG**: Dense vector search with **BAAI/bge-m3** (1024-dimensional embeddings) and **Qdrant** for deep document comprehension.

---

## 🚀 Key Features

### 📁 Supported Multi-Format Ingestion
* **PDF Documents** (`.pdf`) — Page-aware text extraction and layout chunking.
* **Word Documents** (`.docx`) — Paragraphs, headings, and table parsing.
* **Excel Spreadsheets** (`.xlsx`, `.xls`) — Sheet-aware tabular normalization and row indexing.
* **CSV Files** (`.csv`) — Tabular extraction, automated schema profiling, and Pandas analytical querying.
* **PowerPoint Presentations** (`.pptx`) — Slide-level extraction and speaker notes.
* **Structured Data** (`.json`) — Key-value hierarchy traversal and record chunking.
* **Markdown & Plain Text** (`.md`, `.txt`) — Semantic section headers and paragraph chunking.

---

### 🧠 Intelligent Intent Routing & Safe Data Analytics

```text
                             User Question
                                   │
                                   ▼
                       ┌───────────────────────┐
                       │   Intent Classifier   │
                       └───────────┬───────────┘
                                   │
        ┌──────────────────────────┼──────────────────────────┐
        │                          │                          │
        ▼                          ▼                          ▼
 ┌──────────────┐          ┌──────────────┐          ┌────────────────┐
 │   Greeting   │          │  Structured  │          │  Semantic RAG  │
 │  & General   │          │ Data Queries │          │  (Text Docs)   │
 └──────┬───────┘          └──────┬───────┘          └────────┬───────┘
        │                         │                           │
        │                  Pandas Engine              Qdrant + BGE-M3
        │               (Sum/Mean/Top-N/Rank)          (Dense 1024-D)
        │                         │                           │
        └─────────────────────────┼───────────────────────────┘
                                  │
                                  ▼
                    ┌───────────────────────────┐
                    │ Conversational Synthesis  │
                    │   (Gemini / OpenAI LLM)   │
                    └─────────────┬─────────────┘
                                  │
                                  ▼
                      Natural Grounded Response
```

#### Deterministic Analytical Querying
For CSV and Excel datasets, questions like:
- *"Which customer has the highest credit limit?"*
- *"What is the average sales across all regions?"*
- *"Who is the second highest?"* (Handles conversational context and ranking offsets)
- *"Show me the top 5 startups by profit."*
- *"How many passengers survived?"*

are executed deterministically in Pandas, guaranteeing 100% mathematical accuracy.

---

### 🎨 Modern, Distraction-Free UI
- **Unified Chat Workspace**: Single conversational window with permanent focus retention on the typing bar.
- **Direct `+` File Upload**: Click the `+` icon in the typing bar to upload and ingest documents instantly.
- **Real-Time Processing Flow**: Visual travel and embedding pipeline states during ingestion.
- **Progressive Typewriter Streaming**: AI messages type out smoothly with an active pulsing cursor.
- **Active Context Filter**: Selectively toggle indexed documents in the sidebar.
- **Session & Thread Management**: Full multi-thread history with rename and delete capabilities.

---

## 🏗️ System Architecture

```text
 ┌────────────────────────────────────────────────────────────────────────┐
 │                         DocMind.AI Frontend                            │
 │            React 19 • TypeScript • Tailwind CSS • Lucide Icons         │
 └───────────────────────────────────┬────────────────────────────────────┘
                                     │ REST API
                                     ▼
 ┌────────────────────────────────────────────────────────────────────────┐
 │                         FastAPI Backend                                │
 │          Asynchronous REST Controllers • Dependency Injection          │
 ├───────────────────┬───────────────────┬────────────────────────────────┤
 │   Auth Service    │ Document Pipeline │       Chat Service             │
 │   JWT & Passlib   │ Multi-Parsers &   │  Intent Routing & Context      │
 │   Multi-Tenant    │ Ingestion Queue   │  Synthesis Engine              │
 └─────────┬─────────┴─────────┬─────────┴────────────────┬───────────────┘
           │                   │                          │
           ▼                   ▼                          ▼
 ┌───────────────────┐ ┌───────────────┐        ┌──────────────────┐
 │    PostgreSQL     │ │    Storage    │        │      Qdrant      │
 │  Relational Data  │ │ Uploads & Raw │        │  Vector Database │
 │  Users/Messages   │ │ File Binaries │        │  (1024-D BGE-M3) │
 └───────────────────┘ └───────────────┘        └──────────────────┘
```

---

## ⚡ Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/piyushlandge04/DocMind.ai.git
cd DocMind.ai
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and provide your credentials:
```bash
cp .env.example .env
```

Edit `.env`:
```ini
# Application
APP_NAME="DocMind.AI"
APP_ENV="development"
DEBUG=true
PORT=8000

# PostgreSQL Database
DATABASE_URL="postgresql+psycopg://postgres:postgres_password@localhost:5432/rag_chatbot_db"

# Vector Database (Qdrant)
QDRANT_HOST="localhost"
QDRANT_PORT=6333

# LLM & Embeddings (Gemini / OpenAI API)
OPENAI_API_KEY="your-api-key-here"
OPENAI_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"
LLM_MODEL="gemini-3.5-flash-lite"
EMBEDDING_MODEL="BAAI/bge-m3"

# JWT Security
SECRET_KEY="your-super-secret-jwt-key-min-32-characters-long"
```

---

### 3. Start with Docker Compose (Recommended)
```bash
docker-compose up --build
```
- **Frontend**: [http://localhost:3000](http://localhost:3000)
- **Backend API**: [http://localhost:8000](http://localhost:8000)
- **Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Qdrant Dashboard**: [http://localhost:6333/dashboard](http://localhost:6333/dashboard)

---

### 4. Or Run Locally

#### Backend Setup:
```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start backend server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Frontend Setup:
```bash
cd frontend
npm install
npm run dev
```

---

## 🧪 Testing & Quality Assurance

DocMind.AI maintains **100% passing test coverage** across all layers:

### Run Backend Tests (pytest)
```bash
pytest tests/ -v
```
- **65 Backend Tests**: Testing multi-format parsing, chunking metadata preservation, vector retrieval, deterministic Pandas execution, intent classification, JWT authentication, and natural conversation scenarios.

### Run Frontend Tests (vitest)
```bash
npm --prefix frontend run test
```
- **11 Frontend Tests**: Testing chat message rendering, typewriter animation, document uploader, sidebar context filtering, and error states.

See [TESTING_STRATEGY.md](TESTING_STRATEGY.md) for full testing details.

---

## 📚 API Endpoints Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Register a new user |
| `POST` | `/api/v1/auth/login` | Login and receive JWT access token |
| `GET` | `/api/v1/auth/me` | Retrieve authenticated user profile |
| `POST` | `/api/v1/documents/upload` | Upload & ingest multi-format documents |
| `GET` | `/api/v1/documents` | List uploaded documents with parsing status |
| `DELETE`| `/api/v1/documents/{id}` | Delete document and remove vectors from Qdrant |
| `POST` | `/api/v1/chat` | Send question and receive intelligent grounded response |
| `GET` | `/api/v1/conversations` | List conversation threads |
| `DELETE`| `/api/v1/conversations/{id}` | Delete a conversation thread |
| `GET` | `/api/v1/health` | Service health status |

---

## 🛡️ Security & Privacy
- **Multi-Tenant Isolation**: Row-Level & Vector metadata filtering ensures users only access their own files.
- **Safe Structured Execution**: Analytical queries run through bounded Pandas methods without `eval()` or `exec()`.
- **Zero Leaked Secrets**: `.env` and local binary caches are excluded from version control.

---

## 👤 Author

**Piyush Landge**
- GitHub: [@piyushlandge04](https://github.com/piyushlandge04)
- Repository: [DocMind.ai](https://github.com/piyushlandge04/DocMind.ai)

---

## 📄 License
This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
