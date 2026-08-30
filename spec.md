# RAG-Based College Chatbot — Technical and Product Specification

## 1. Executive Summary
The RAG-Based College Chatbot is an enterprise-grade AI system designed for universities and higher education institutions. It enables students, faculty, and administrative staff to query college regulations, admissions, fees, hostel rules, course structures, and placement policies, receiving precise, strictly grounded answers with source document citations and exact page references.

---

## 2. Core Architecture Pipeline
The mandatory end-to-end data and query flow:
```
College PDF / Doc Upload
        ↓
Text & Page-Aware Extraction (PyPDF / Document Parsers)
        ↓
Cleaning, Normalization & Semantic Chunking (600 chars, 120 overlap)
        ↓
Embedding Generation (Google Gemini / Sentence-Transformers / Cosine Vectors)
        ↓
Vector Database Ingestion (ChromaDB Collection with Rich Metadata)
        ↓
User Multi-Turn Question → Query Embedding
        ↓
Top-K Vector Similarity Search with Distance-to-Score Normalization
        ↓
Relevance Scoring & Threshold Validation (>= 0.65 threshold)
        ↓
Grounding Verification & Context Injection
        ↓
Strict Anti-Hallucination LLM Prompting (Gemini 2.0 Flash / Groq / OpenAI)
        ↓
Final Grounded Answer + Explicit Source Badges (Doc Name, Page #, Similarity Score)
```

---

## 3. Technology Stack

### Frontend
- **Framework**: React 18 / 19 with Vite
- **Routing**: React Router DOM (v6+)
- **Styling**: Tailwind CSS, Modern Glassmorphism & Micro-animations
- **Icons**: Lucide React
- **HTTP Client**: Axios with JWT Interceptors & Error Handlers
- **State Management**: Zustand / React Context with LocalStorage persistence
- **Markdown & Code Rendering**: `react-markdown` + `remark-gfm` + syntax highlighting

### Backend
- **Framework**: FastAPI (Async Python 3.11+)
- **Data Validation & Schemas**: Pydantic v2
- **Authentication**: JWT (JSON Web Tokens) with HS256, Passlib + Bcrypt hashing
- **Database**: SQLite (SQLAlchemy async/sync with WAL mode) & support for MongoDB/PostgreSQL
- **Vector Database**: ChromaDB (Persistent storage with cosine distance metric)
- **PDF Extraction**: `pypdf` with page-by-page mapping and error recovery
- **LLM Integrations**: Google Gemini API (`google-generativeai`), Groq API, OpenAI API, and Grounded Local Fallback

---

## 4. Key Entities & Database Schemas

### 4.1 Users
- `id` (UUID / Integer Primary Key)
- `email` (Unique string)
- `full_name` (String)
- `hashed_password` (String)
- `role` (`student` | `admin`)
- `department` (String, optional)
- `created_at` (Timestamp)

### 4.2 Documents
- `id` (UUID / Integer Primary Key)
- `title` (String)
- `filename` (String)
- `file_path` (String)
- `file_size` (Integer bytes)
- `file_type` (String: `pdf`, `txt`, `md`, `docx`)
- `category` (Admissions, Academics, Hostels, Fees & Scholarships, Examinations, Campus Life, Placements, General)
- `department` (Computer Science, Electrical, Administration, Accounts, Examination Cell, All)
- `status` (`UPLOADED`, `PROCESSING`, `PROCESSED`, `FAILED`)
- `chunk_count` (Integer)
- `error_message` (String, optional)
- `created_at` / `updated_at` (Timestamp)

### 4.3 Document Chunks
- `id` (String / UUID)
- `document_id` (Foreign Key to Document)
- `chunk_index` (Integer)
- `page_number` (Integer, 1-indexed)
- `content` (Text)
- `metadata` (JSON: title, category, department, page, doc_id)
- `vector_id` (String in ChromaDB)

### 4.4 Conversations & Messages
- `Conversation`: `id`, `user_id`, `title`, `created_at`, `updated_at`
- `Message`: `id`, `conversation_id`, `sender` (`user` | `assistant`), `content`, `sources` (JSON array of citations), `is_grounded` (Boolean), `created_at`
- `Feedback`: `id`, `message_id`, `user_id`, `rating` (+1 or -1), `comment`, `created_at`

---

## 5. API Endpoint Specifications

### Authentication (`/api/auth`)
- `POST /register`: Create a new user account (student or admin with secret key)
- `POST /login`: Authenticate and receive JWT Bearer token
- `GET /me`: Return currently authenticated user profile and permissions
- `POST /logout`: Invalidate session on client

### Documents (`/api/documents`)
- `POST /upload`: Upload PDF/Doc with category & department tags (Admin only)
- `GET /`: List all documents with filtering, status, and search
- `GET /{id}`: Retrieve document details and preview extracted chunks
- `POST /{id}/process`: Ingest, extract, chunk, embed, and store in ChromaDB
- `POST /{id}/reprocess`: Clear old vectors and re-index
- `DELETE /{id}`: Remove document file, database records, and ChromaDB vectors
- `PATCH /{id}/metadata`: Update title, category, or department

### Chat & RAG (`/api/chat`)
- `POST /conversations`: Create a new chat session
- `GET /conversations`: List user's conversation threads
- `GET /conversations/{id}`: Fetch message history for a conversation
- `DELETE /conversations/{id}`: Delete a conversation and associated messages
- `POST /query`: Core RAG query endpoint. Performs query contextualization, semantic retrieval, relevance verification, LLM answer synthesis, and source attribution
- `POST /feedback`: Submit user feedback (positive/negative + notes)
- `GET /suggested-questions`: Get starter prompt recommendations

### Admin & Analytics (`/api/admin`)
- `GET /metrics`: Aggregated stats (total docs, processed, chunks, questions, feedback satisfaction score)
- `GET /activity`: Recent audit log (uploads, queries, feedback)
- `GET /users`: List of registered users and roles

### System & Health (`/api/health`)
- `GET /`: Check status of API, Database, ChromaDB, and Embedding/LLM service

---

## 6. Anti-Hallucination & Unknown Question Handling
When user questions have insufficient semantic similarity to the indexed knowledge base (< threshold 0.65):
1. The RAG engine detects weak or zero relevance.
2. The LLM is strictly instructed: "Answer ONLY based on the provided college documents. If the context does not contain the answer, state clearly: 'I couldn't find this information in the available college documents.'"
3. The response is flagged with `is_grounded: false` and sources list `[]`.

---

## 7. Source Citations
Every grounded response includes structured citation objects:
- `document_id`: Unique document ID
- `document_name`: Clean original document name
- `page_number`: Exact PDF page number (1-indexed)
- `category`: Document category tag
- `department`: Department tag
- `similarity_score`: Cosine similarity percentage (e.g. 89%)
- `excerpt`: Context snippet used for grounding
