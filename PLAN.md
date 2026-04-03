# HR Chatbot — Multi-Tenant RAG System

## Context
Build a RAG-based chatbot for an HR company that serves multiple clients. Employees authenticate with their client email (OTP), then ask HR questions — the system retrieves answers only from that client's HR documents/policies.

## Tech Stack
| Layer | Choice |
|-------|--------|
| LLM | Anthropic Claude (via `anthropic` SDK) |
| Frontend | Streamlit |
| Vector DB | ChromaDB (with metadata filtering by client) |
| Doc Format | PDF (`PyPDF2` / `pdfplumber`) |
| Embeddings | Anthropic / or `sentence-transformers` (local, free) |
| OTP Auth | Email OTP via `smtplib` (SMTP) |
| Doc Storage | Local filesystem — one folder per client |

## Architecture Overview
```
documents/
  ├── client_a/
  │   ├── leave_policy.pdf
  │   └── handbook.pdf
  └── client_b/
      └── policies.pdf

Employee → Streamlit UI → OTP Auth (email) → Chat Interface
                                                  ↓
                                        Query → ChromaDB (filtered by client_id)
                                                  ↓
                                        Retrieved chunks + conversation history + query → Claude API
                                                  ↓
                                        Answer displayed (& appended to session history)
```

## Implementation Steps

### Step 1: Project Setup & Config
- Initialize Python project with `requirements.txt`
- Create config module for API keys (Anthropic, SMTP), paths
- Set up folder structure: `app/`, `documents/`, `scripts/`
- **Tools:** `python-dotenv`, `pydantic-settings`

### Step 2: PDF Ingestion Pipeline
- Read PDFs from `documents/<client_id>/` folders
- Extract text from PDFs, split into chunks (500-800 tokens with overlap)
- Generate embeddings for each chunk
- Store in ChromaDB with `client_id` metadata on each chunk
- Build a CLI script: `python ingest.py --client <client_id>` to ingest/re-ingest docs for a client
- **Tools:** `pdfplumber`, `langchain.text_splitter.RecursiveCharacterTextSplitter`, `chromadb`, `sentence-transformers`

### Step 3: RAG Query Pipeline (with Conversational Context)
- Accept user query + `client_id`
- Generate query embedding → search ChromaDB filtered by `where={"client_id": client_id}`
- Retrieve top-k relevant chunks (k=5)
- Build prompt with: system instructions + retrieved context + **last N conversation pairs (configurable, default=5)** + current user question
- This allows follow-up questions like "what about for maternity?" after asking about leave policy
- Conversation history is maintained in `st.session_state.messages`; only the **last N Q&A pairs** are sent to Claude (sliding window) to manage token usage and cost
- Call Claude API (using `messages` API with multi-turn conversation), return answer
- **Tools:** `anthropic` SDK, `chromadb`

### Step 4: OTP Authentication (Email)
- Employee enters their email on login screen
- Backend validates email domain against registered client domains (e.g., `@clienta.com` → `client_a`)
- Generate 6-digit OTP, send via SMTP to that email
- Store OTP temporarily (in-memory dict with expiry)
- Employee enters OTP → verified → session starts with `client_id` set
- **Tools:** `smtplib`, `random`, `streamlit.session_state`

### Step 5: Streamlit Chat UI
- **Login page:** Email input → OTP input → verified
- **Chat page:** Chat-style interface with message history (session-only)
- Show which client org the user is logged in as
- Logout button to reset session
- Clean, professional styling
- **Tools:** `streamlit`, `st.chat_message`, `st.chat_input`, `st.session_state`

### Step 6: Client Management Config
- Simple JSON/YAML config file mapping client IDs → allowed email domains
- Example: `{"client_a": {"name": "Acme Corp", "domains": ["acme.com"]}, ...}`
- Used by auth module to validate emails and resolve `client_id`

## Verification
1. Add sample PDF documents for 2 test clients in `documents/`
2. Run `python ingest.py --client client_a` — verify chunks stored in ChromaDB
3. Start app with `streamlit run app.py`
4. Login with a test client email → receive OTP → enter OTP
5. Ask HR questions → verify answers come only from that client's documents
6. Login as different client → verify document isolation (no cross-client leakage)
