# DocMind.AI

> A production-oriented multi-format AI document assistant powered by Retrieval-Augmented Generation (RAG), semantic search, and large language models.

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-Frontend-61DAFB?logo=react)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791?logo=postgresql)](https://www.postgresql.org/)
[![Qdrant](https://img.shields.io/badge/Qdrant-Vector_DB-FF4F64)](https://qdrant.tech/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker)](https://www.docker.com/)

---

## Overview

**DocMind.AI** is an AI-powered document intelligence platform that allows users to upload multiple types of files and interact with their content using natural language.

The system uses **Retrieval-Augmented Generation (RAG)** to retrieve relevant information from uploaded documents before generating an answer with an LLM.

Instead of relying only on the model's pretrained knowledge, the chatbot grounds its responses in the user's uploaded data.

### Supported File Formats

* PDF
* DOCX
* XLSX
* XLS
* CSV
* TXT
* JSON
* Markdown
* PPTX

---

## Key Features

### Multi-Format Document Processing

Automatically detects the uploaded file type and routes it through the appropriate parser.

* PDF text and page extraction
* DOCX paragraph and table extraction
* Excel sheet and row extraction
* CSV structured-data extraction
* JSON parsing
* Markdown and text processing
* PowerPoint slide extraction

### Retrieval-Augmented Generation

Complete RAG pipeline:

```text
Document
   ↓
Parser
   ↓
Normalized Content
   ↓
Chunking
   ↓
BGE-M3 Embeddings
   ↓
Qdrant
   ↓
Semantic Retrieval
   ↓
Relevant Context
   ↓
LLM
   ↓
Grounded Answer
```

### Source-Aware Answers

Responses include document metadata such as:

* Filename
* Page number
* Sheet name
* Row number
* Slide number
* Similarity score

### Structured Data Intelligence

Excel and CSV files can be handled using a dedicated data-analysis layer for questions such as:

```text
"What is the average revenue?"

"Which customer has the highest credit limit?"

"Show customers from India."

"What was the total revenue in 2025?"
```

This prevents structured numerical questions from relying entirely on semantic vector search.

### Conversation History

Users can create and manage multiple conversations.

* New conversations
* Persistent chat history
* Conversation titles
* Message history
* Conversation deletion

### Authentication

The application supports user authentication and authorization.

Users can only access:

* Their own documents
* Their own conversations
* Their own retrieved knowledge

### Production-Oriented Architecture

The system is designed with separate services for:

* Document ingestion
* Parsing
* Chunking
* Embeddings
* Vector retrieval
* LLM generation
* Structured data analysis
* Authentication
* API management

---

# System Architecture

```text
                         ┌─────────────────────┐
                         │      Frontend       │
                         │ React / Next.js     │
                         └──────────┬──────────┘
                                    │
                              REST API
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │    FastAPI Backend  │
                         └──────────┬──────────┘
                                    │
                ┌───────────────────┼───────────────────┐
                │                   │                   │
                ▼                   ▼                   ▼
        ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
        │ PostgreSQL   │    │    Qdrant    │    │File Storage  │
        │              │    │ Vector DB    │    │              │
        └──────────────┘    └──────┬───────┘    └──────────────┘
                                   │
                                   ▼
                            BGE-M3 Embeddings
                                   │
                                   ▼
                              RAG Retrieval
                                   │
                       ┌───────────┴───────────┐
                       │                       │
                       ▼                       ▼
                  Document RAG          Data Analysis
                       │                       │
                       └───────────┬───────────┘
                                   ▼
                              OpenAI LLM
                                   │
                                   ▼
                         Answer + Citations
```

---

# RAG Workflow

## 1. Document Upload

The user uploads one or more supported files.

```text
File
 ↓
Validation
 ↓
Storage
 ↓
PostgreSQL metadata
```

## 2. File Detection

The backend identifies the file type and selects the correct parser.

```text
.pdf   → PDF Parser
.docx  → DOCX Parser
.xlsx  → Excel Parser
.csv   → CSV Parser
.json  → JSON Parser
.pptx  → PowerPoint Parser
```

## 3. Content Extraction

The parser converts the source document into normalized content while preserving metadata.

Example:

```json
{
  "document_id": "123",
  "text": "Python is a programming language.",
  "metadata": {
    "filename": "python.pdf",
    "page": 12
  }
}
```

## 4. Chunking

Large documents are divided into smaller chunks.

Each chunk retains its source metadata.

## 5. Embeddings

The **BGE-M3** embedding model converts each chunk into a numerical vector.

```text
Text
 ↓
BGE-M3
 ↓
Embedding Vector
 ↓
Qdrant
```

## 6. Vector Storage

Embeddings and metadata are stored in Qdrant.

## 7. User Query

When the user asks a question:

```text
Question
 ↓
BGE-M3
 ↓
Query Vector
```

## 8. Retrieval

Qdrant performs semantic similarity search and returns the most relevant chunks.

## 9. Context Construction

The retrieved chunks are combined with the user's question.

## 10. LLM Generation

The context is provided to the LLM to generate a grounded answer.

## 11. Source Attribution

The API returns the answer together with the retrieved source information.

---

# Technology Stack

## Backend

| Technology | Purpose                   |
| ---------- | ------------------------- |
| Python     | Core programming language |
| FastAPI    | REST API                  |
| Pydantic   | Data validation           |
| SQLAlchemy | ORM                       |
| Alembic    | Database migrations       |
| Uvicorn    | ASGI server               |

## AI / RAG

| Technology | Purpose                     |
| ---------- | --------------------------- |
| BGE-M3     | Text embeddings             |
| Qdrant     | Vector database             |
| OpenAI API | LLM generation              |
| RAG        | Grounded question answering |

## Document Processing

| Library       | Purpose               |
| ------------- | --------------------- |
| PyMuPDF       | PDF extraction        |
| python-docx   | DOCX processing       |
| pandas        | CSV/data analysis     |
| openpyxl      | Excel processing      |
| python-pptx   | PowerPoint extraction |
| BeautifulSoup | HTML processing       |

## Database

* PostgreSQL
* Qdrant

## Frontend

* React / Next.js
* TypeScript
* Tailwind CSS

## Infrastructure

* Docker
* Docker Compose

---

# Project Structure

```text
universal-rag-chatbot/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   │       ├── auth.py
│   │   │       ├── documents.py
│   │   │       ├── conversations.py
│   │   │       └── chat.py
│   │   │
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   └── logging.py
│   │   │
│   │   ├── db/
│   │   │   ├── database.py
│   │   │   ├── session.py
│   │   │   └── base.py
│   │   │
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   │
│   │   ├── services/
│   │   │   ├── parsers/
│   │   │   ├── chunking/
│   │   │   ├── embedding/
│   │   │   ├── vector_store/
│   │   │   ├── retrieval/
│   │   │   ├── rag/
│   │   │   ├── llm/
│   │   │   └── data_analysis/
│   │   │
│   │   ├── utils/
│   │   └── main.py
│   │
│   ├── alembic/
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── types/
│   │   └── utils/
│   │
│   ├── package.json
│   └── Dockerfile
│
├── documents/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

---

# Database Design

## PostgreSQL

PostgreSQL stores application-level information.

### Users

```text
users
├── id
├── email
├── password_hash
├── created_at
└── updated_at
```

### Documents

```text
documents
├── id
├── user_id
├── filename
├── original_filename
├── file_type
├── mime_type
├── file_size
├── storage_path
├── status
├── page_count
├── created_at
└── updated_at
```

### Conversations

```text
conversations
├── id
├── user_id
├── title
├── created_at
└── updated_at
```

### Messages

```text
messages
├── id
├── conversation_id
├── role
├── content
└── created_at
```

## Qdrant

Qdrant stores:

```text
Embedding Vector
+
Chunk Text
+
Document Metadata
```

Example metadata:

```json
{
  "document_id": "123",
  "filename": "sales.xlsx",
  "file_type": "xlsx",
  "sheet": "Sales",
  "row": 25,
  "text": "Laptop | 120 | 500000"
}
```

---

# API Endpoints

## Authentication

```text
POST /api/v1/auth/register
POST /api/v1/auth/login
GET  /api/v1/auth/me
```

## Documents

```text
POST   /api/v1/documents/upload
GET    /api/v1/documents
GET    /api/v1/documents/{document_id}
DELETE /api/v1/documents/{document_id}
POST   /api/v1/documents/{document_id}/process
```

## Conversations

```text
POST   /api/v1/conversations
GET    /api/v1/conversations
GET    /api/v1/conversations/{conversation_id}
DELETE /api/v1/conversations/{conversation_id}
```

## Chat

```text
POST /api/v1/chat
```

Example request:

```json
{
  "conversation_id": "conversation-id",
  "question": "What is the total revenue?"
}
```

Example response:

```json
{
  "answer": "The total revenue was ...",
  "sources": [
    {
      "filename": "sales.xlsx",
      "sheet": "Sales",
      "row": 25,
      "score": 0.91
    }
  ]
}
```

## Health

```text
GET /health
```

---

# Installation

## Prerequisites

Install:

* Python 3.11+
* Node.js 20+
* Docker
* Docker Compose
* Git

## Clone Repository

```bash
git clone <YOUR_REPOSITORY_URL>

cd universal-rag-chatbot
```

## Backend Setup

```bash
cd backend

python3 -m venv venv

source venv/bin/activate

pip install -r requirements.txt
```

## Environment Variables

Create:

```text
.env
```

Example:

```env
OPENAI_API_KEY=your_api_key

DATABASE_URL=postgresql://postgres:postgres@postgres:5432/ragdb

QDRANT_URL=http://qdrant:6333

JWT_SECRET_KEY=change_this_secret

EMBEDDING_MODEL=BAAI/bge-m3
```

Never commit `.env` to GitHub.

---

# Run with Docker

From the project root:

```bash
docker compose up --build
```

Stop:

```bash
docker compose down
```

View logs:

```bash
docker compose logs -f
```

Rebuild:

```bash
docker compose up --build
```

---

# Local Development

## Start Qdrant

```bash
docker run -p 6333:6333 qdrant/qdrant
```

## Start PostgreSQL

Run PostgreSQL locally or through Docker.

## Start Backend

```bash
cd backend

source venv/bin/activate

uvicorn app.main:app --reload
```

## Start Frontend

```bash
cd frontend

npm install

npm run dev
```

---

# Example Workflow

### Upload

Upload:

```text
financial_report.pdf
sales.xlsx
customers.csv
company_policy.docx
presentation.pptx
```

### Ask questions

```text
"What are the main findings in the financial report?"

"Who is the customer with the highest credit limit?"

"What was the total revenue in 2025?"

"What does the company policy say about leave?"

"Summarize slide 15."

"Compare the sales figures between 2024 and 2025."
```

The system determines the appropriate retrieval or structured-data workflow and returns an answer with supporting sources where available.

---

# Security

The application is designed with security considerations including:

* JWT authentication
* Password hashing
* User-level authorization
* Document ownership checks
* File type validation
* File size validation
* Unique file naming
* Environment-based secrets
* Qdrant metadata filtering
* Controlled structured-data operations
* No arbitrary code execution from LLM-generated output

API keys and secrets must never be committed to the repository.

---

# RAG Design Principles

The system follows several important RAG principles:

### Grounded Generation

The LLM should answer using retrieved context rather than inventing information.

### Source Attribution

Retrieved information should retain its original source metadata.

### Separation of Responsibilities

```text
PostgreSQL
    ↓
Application Data

Qdrant
    ↓
Semantic Retrieval

LLM
    ↓
Natural Language Generation
```

### Structured Data Handling

Excel and CSV data may require computation rather than simple semantic retrieval.

```text
Question
   ↓
Classifier
   ↓
RAG or Data Analysis
   ↓
Answer
```

---

# Performance Considerations

Potential production optimizations include:

* Batch embedding generation
* Connection pooling
* Asynchronous API operations
* Background document processing
* Cached embeddings
* Metadata filtering
* Top-k optimization
* Retrieval score thresholds
* Reranking
* Streaming LLM responses
* PostgreSQL indexing
* Qdrant indexing
* File size limits

---

# Future Improvements

Planned improvements may include:

* Hybrid search
* Cross-encoder reranking
* OCR for scanned PDFs
* Multilingual document support
* Image and table understanding
* Advanced Excel analytics
* Document preview
* Citation highlighting
* Voice interaction
* Streaming responses
* RAG evaluation dashboard
* Admin dashboard
* Usage analytics
* Model selection
* Cloud deployment
* Kubernetes deployment
* Observability and tracing

---

# RAG Evaluation

The system can be evaluated using metrics such as:

* Retrieval relevance
* Context precision
* Context recall
* Answer relevance
* Faithfulness
* Hallucination rate
* Response latency

Evaluation datasets should contain:

```text
Question
Expected Answer
Relevant Document
Relevant Page / Row / Sheet
```

This allows retrieval and generation quality to be measured independently.

---

# Development Roadmap

```text
[x] Project architecture
[ ] FastAPI backend
[ ] PostgreSQL
[ ] File upload
[ ] Multi-format parsers
[ ] Document chunking
[ ] BGE-M3 embeddings
[ ] Qdrant integration
[ ] RAG retrieval
[ ] LLM generation
[ ] Source citations
[ ] Excel/CSV analysis
[ ] Authentication
[ ] Conversation history
[ ] React frontend
[ ] Docker
[ ] Testing
[ ] RAG evaluation
[ ] Production optimization
```

---

# Why This Project?

Traditional chatbots answer using general model knowledge.

This system allows an organization or individual to interact with their own data.

```text
Traditional LLM

User → LLM → Answer


Universal RAG Chatbot

User
 ↓
Own Documents
 ↓
Retrieval
 ↓
Relevant Context
 ↓
LLM
 ↓
Grounded Answer
```

The architecture demonstrates practical skills in:

* Backend development
* REST API design
* Database engineering
* Vector databases
* Embeddings
* Retrieval-Augmented Generation
* LLM integration
* Document processing
* Structured data analysis
* Authentication
* Frontend development
* Docker
* AI system evaluation

---

# License

This project is intended for educational, portfolio, and research purposes.

Add your preferred license before making the repository public.

---

# Author

**Piyush Landge**

Computer Science Graduate | AI Engineer | Python Backend Engineer

Interested in:

* Artificial Intelligence
* Generative AI
* RAG Systems
* Machine Learning
* Backend Engineering
* AI-powered Applications

---

## Project Status

**Status:** In Development

The architecture is designed to evolve from a local development project into a production-ready AI document intelligence platform.
