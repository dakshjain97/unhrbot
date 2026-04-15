# HR Assistant — Operations Guide

A multi-tenant RAG chatbot for HR operations. Employees authenticate with their company email (OTP) and get answers sourced exclusively from their organisation's HR documents.

---

## Initial Setup (One-time)

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
Edit `.env` and fill in:

| Key | Description |
|-----|-------------|
| `GROQ_API_KEY` | Free key from [console.groq.com](https://console.groq.com) |
| `SMTP_HOST` | SMTP server (default: `smtp.gmail.com`) |
| `SMTP_PORT` | SMTP port (default: `587`) |
| `SMTP_USER` | Your sending email address |
| `SMTP_PASSWORD` | Gmail app password (not your regular password) |
| `SMTP_FROM` | From address shown in OTP emails |

### 3. Launch the app
```bash
streamlit run app.py
```

---

## Adding a New Client

### Step 1 — Register the client in `clients.json`

Open `clients.json` and add an entry:

```json
{
  "existing_client": { ... },

  "new_client_id": {
    "name": "Client Display Name",
    "domains": ["clientdomain.com"]
  }
}
```

- `new_client_id` — a short, lowercase, underscore-separated identifier (e.g. `acme_corp`). Used internally and as the folder name.
- `name` — shown to employees in the UI after they log in.
- `domains` — list of email domains for this client's employees. Employees with a matching domain will be routed to this client automatically.

> Multiple domains are supported: `"domains": ["clientdomain.com", "clientdomain.in"]`

### Step 2 — Create the documents folder

```bash
mkdir documents/new_client_id
```

The folder name must exactly match the `client_id` used in `clients.json`.

### Step 3 — Add HR documents

Drop PDF files into `documents/new_client_id/`:

```
documents/
└── new_client_id/
    ├── employee_handbook.pdf
    ├── leave_policy.pdf
    └── code_of_conduct.pdf
```

### Step 4 — Ingest the documents

```bash
python scripts/ingest.py --client new_client_id
```

You will see output like:
```
Ingesting documents for: new_client_id
  Processing: employee_handbook.pdf
    → 42 chunks
  Processing: leave_policy.pdf
    → 18 chunks
  Done — 2 file(s), 60 chunks stored.
```

The client is now live. Employees with a matching email domain can log in and start asking questions immediately.

---

## Updating Documents for an Existing Client

When HR policies change or new documents are added:

### Step 1 — Update the files

Add, remove, or replace PDFs in `documents/client_id/`.

### Step 2 — Re-ingest

```bash
python scripts/ingest.py --client client_id
```

Re-ingesting automatically deletes the client's old document chunks before indexing the new ones — no duplicates.

> To re-ingest all clients at once:
> ```bash
> python scripts/ingest.py --all
> ```

---

## Adding a New Email Domain to an Existing Client

If a client acquires a new domain or has employees on a different domain:

1. Open `clients.json`
2. Add the new domain to the client's `domains` list:

```json
"acme_corp": {
  "name": "Acme Corp",
  "domains": ["acme.com", "acme.in"]
}
```

No re-ingestion needed — this only affects authentication routing.

---

## HRMS Leave Balance Tool (Zoho People)

The chatbot now supports tool-based leave balance checks through Zoho People.

When an employee asks a leave-balance question (for example, "How many leaves do I have?"), the assistant can:

1. Trigger the `get_leave_balance` tool call.
2. Fetch live leave data from Zoho People using the authenticated employee email.
3. Return a natural-language answer based on the tool response.

If HRMS is not configured for a client, tool calls are skipped and the chatbot falls back to document-only answers.

### Configure Zoho People for a Client

Add an `hrms` block inside that client in `clients.json`:

```json
"unhr": {
  "name": "UNHR",
  "domains": ["gmail.com"],
  "hrms": {
    "provider": "zoho_people",
    "client_id": "YOUR_ZOHO_OAUTH_CLIENT_ID",
    "base_url": "https://people.zoho.in/people/api"
  }
}
```

Then set these environment variables in your `.env` (replace `UNHR` with your `client_id` uppercased):

```bash
UNHR_ZOHO_CLIENT_SECRET=your_zoho_client_secret
UNHR_ZOHO_REFRESH_TOKEN=your_zoho_refresh_token
```

Required naming pattern for secrets:

- `<CLIENT_ID_UPPER>_ZOHO_CLIENT_SECRET`
- `<CLIENT_ID_UPPER>_ZOHO_REFRESH_TOKEN`

### How It Works Internally

- Tool definitions are attached only when `hrms_config` exists for the current client.
- The assistant can request `get_leave_balance` in a tool-call step.
- The app executes the HRMS adapter and appends a `tool` message with the JSON result.
- A second LLM call converts that tool output into the final user-facing answer.

### Validate HRMS Integration

Run:

```bash
pytest tests/test_hrms.py -v
```

---

## Running Smoke Tests

### Test the RAG pipeline
```bash
python tests/test_rag.py --client client_id --query "What is the leave policy?"
```

### Test OTP authentication
```bash
python tests/test_auth.py --email you@clientdomain.com
```

---

## Project Structure

```
unhrbot/
├── app.py                  ← Streamlit app entry point
├── clients.json            ← Client registry (names + email domains)
├── .env                    ← API keys and SMTP config (never commit this)
├── requirements.txt
│
├── app/
│   ├── auth.py             ← OTP generation, email sending, verification
│   ├── chat_engine.py      ← LLM calls with conversational context
│   ├── clients.py          ← Email domain → client_id resolution
│   ├── config.py           ← Settings loaded from .env
│   ├── embedder.py         ← Sentence-transformer embeddings
│   ├── hrms/
│   │   ├── base.py         ← HRMS adapter interface
│   │   ├── registry.py     ← Provider registry/factory
│   │   └── zoho_people.py  ← Zoho People leave balance integration
│   ├── ingestion.py        ← PDF parsing, chunking, ChromaDB storage
│   └── retriever.py        ← ChromaDB search filtered by client
│
├── documents/
│   └── <client_id>/        ← One folder per client, PDFs go here
│
├── scripts/
│   └── ingest.py           ← CLI ingestion tool
│
└── tests/
    ├── test_rag.py          ← RAG pipeline smoke test
    ├── test_auth.py         ← OTP auth smoke test
    └── test_hrms.py         ← HRMS + tool-call integration tests
```
