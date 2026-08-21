# Universal AI RAG Chatbot - Complete Testing Strategy

This document outlines the testing architecture, suites, fixtures, mocking mechanisms, and test execution procedures for both backend and frontend layers of the Universal AI RAG Chatbot.

---

## 1. Testing Architecture Overview

```
                          TESTING SUITE ARCHITECTURE
 ┌────────────────────────────────────────────────────────────────────────────┐
 │                               BACKEND TESTS                                │
 │                              (pytest + AnyIO)                              │
 │                                                                            │
 │  ┌───────────────────────┐ ┌───────────────────────┐ ┌───────────────────┐ │
 │  │      Unit Tests       │ │   API / Integration   │ │ Multi-Tenancy &   │ │
 │  │ (Fast, 100% Mocked)   │ │  (DB & Async Pipelines│ │  Authorization   │ │
 │  ├───────────────────────┤ ├───────────────────────┤ ├───────────────────┤ │
 │  │ • PDF, DOCX, XLSX, CSV│ │ • Document Ingestion  │ │ • JWT Auth & Hash │ │
 │  │ • Semantic Chunking   │ │ • Qdrant Retrieval    │ │ • Tenant Vectors  │ │
 │  │ • Mocked OpenAI LLM   │ │ • Hybrid RAG + Pandas │ │ • Document Isolation│ │
 │  │ • Mocked Embeddings   │ │ • Conversations CRUD  │ │ • Thread Isolation│ │
 │  └───────────────────────┘ └───────────────────────┘ └───────────────────┘ │
 └────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
 ┌────────────────────────────────────────────────────────────────────────────┐
 │                               FRONTEND TESTS                               │
 │                 (Vitest + React Testing Library + JSDOM)                   │
 │                                                                            │
 │  ┌───────────────────────┐ ┌───────────────────────┐ ┌───────────────────┐ │
 │  │    File Upload UI     │ │  Chat & Citations UI  │ │ Conversation &    │ │
 │  ├───────────────────────┤ ├───────────────────────┤ │   Error States    │ │
 │  │ • Drag & Drop Dropzone│ │ • User/AI Msg Bubbles │ ├───────────────────┤ │
 │  │ • Format Badges       │ │ • Markdown & Tables   │ │ • Thread Select/New│ │
 │  │ • Progress Queue      │ │ • Source Cards Click  │ │ • Retry Prompts   │ │
 │  │ • File Selection Valid│ │ • Coordinate Labels   │ │ • Auth Modal State│ │
 │  └───────────────────────┘ └───────────────────────┘ └───────────────────┘ │
 └────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Backend Test Suites (`pytest`)

### A. Document Parsers (`tests/test_parsers.py`)
- **PDF Parser (`PyPDFParser`)**: Page-by-page extraction, page numbers in metadata, whitespace trimming.
- **DOCX Parser (`DocxParser`)**: Paragraph hierarchy, tables, document body extraction.
- **Excel Parser (`ExcelParser`)**: Multi-sheet workbook parsing, tabular rows formatting, `(sheet, row)` coordinates.
- **CSV Parser (`CsvParser`)**: Comma/delimiter parsing, column header preservation, row metadata mapping.
- **JSON Parser (`JsonParser`)**: Nested dictionaries, lists of objects, hierarchical key paths flattening.
- **PPTX & Markdown Parsers**: Slide extraction and Markdown section parsing.

### B. Semantic Chunking (`tests/test_chunking.py`)
- **Fixed-size & Overlap**: Strict chunk size limits, overlap windowing to prevent context loss at chunk boundaries.
- **Sentence Boundary Awareness**: Sentence-level splitting without cutting words or sentences in half.
- **Metadata Inheritance**: Inherits `page`, `sheet`, `row`, `slide`, and `filename` across all generated chunk objects.

### C. Mocked AI & Embedding Layer (`tests/test_mocked_llm_and_embeddings.py`)
- **Zero-External API Requirement**: Fully mocked OpenAI Responses API and `SentenceTransformer` embeddings.
- **1024-Dimensional Unit Vectors**: Generates and validates 1024-dim BGE-M3 unit-normalized vectors.
- **Grounded Prompt Construction**: Verifies strict anti-hallucination prompts, refusal fallback behavior, and inline citation parsing.

### D. Multi-Tenant Authentication & Permissions (`tests/test_auth_api.py`)
- **Cryptographic Security**: Native `bcrypt` password hashing and verification, HS256 JWT encoding/decoding.
- **Document Isolation**: User A cannot view, retrieve, or delete User B's documents.
- **Conversation Isolation**: User A cannot read or modify User B's conversation threads.
- **Qdrant Vector Partitioning**: Searches automatically filter payloads by `user_id == current_user.id`.

### E. Hybrid Chat & Data Analysis (`tests/test_structured_analysis.py`, `tests/test_chat_endpoint.py`)
- **Intent Classification**: Classifies queries into Semantic RAG vs. Structured Data Analysis.
- **Deterministic Pandas Engine**: Computes aggregations, filters, averages, and group-bys safely without arbitrary code execution.
- **Dual-Context LLM Synthesis**: Combines structured calculation results with retrieved text context.

---

## 3. Frontend Test Suites (`Vitest` + `Testing Library`)

| Component / Feature | Test File | Key Scenarios Tested |
| :--- | :--- | :--- |
| **File Upload** | `src/tests/DocumentUploader.test.tsx` | Drag-and-drop dropzone, supported format indicators (`PDF`, `DOCX`, `EXCEL`, `CSV`, `PPTX`, etc.), file picker events, queue item state rendering |
| **Chat Interface** | `src/tests/ChatMessage.test.tsx` | User bubble text, assistant bubble markdown formatting, timestamps, source chips rendering |
| **Source Citations** | `src/tests/SourceCitations.test.tsx` | PDF page badges, Excel Sheet/Row coordinate labels, match score percentage display, interactive drawer selection callback |
| **Conversation History** | `src/tests/Sidebar.test.tsx` | Conversation thread listing, active thread highlighting, thread selection events, New Chat button trigger |
| **Error States** | `src/tests/ErrorStates.test.tsx` | Network/API error messages, retry prompt rendering, auth modal open/close state fallbacks |

---

## 4. How to Run Tests

### Run All Unit & Frontend Tests (Quick & Offline)
```bash
# Run backend offline unit tests
pytest tests/test_parsers.py tests/test_chunking.py tests/test_llm_service.py tests/test_mocked_llm_and_embeddings.py -v

# Run frontend Vitest component tests
npm --prefix frontend run test
```

### Run Full Integration Test Suite (Requires DB & Qdrant)
```bash
# Run full backend pytest suite
pytest tests/ -v

# Run full frontend test suite
npm run test:frontend
```
