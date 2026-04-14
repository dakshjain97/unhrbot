## Plan: Zoho People Leave Management Tool Integration

**TL;DR**: Add LLM function/tool calling to the chat engine so the bot can fetch leave balances from Zoho People on behalf of authenticated employees. HRMS integration is per-client configurable — clients without Zoho People simply don't get the tool.

**Steps**

### Phase 1: Per-Client HRMS Configuration
1. Extend `clients.json` schema to include an optional `hrms` block per client (e.g. `"hrms": {"provider": "zoho_people", ...}`)
2. Update `app/clients.py` to expose a helper like `get_hrms_config(client_id)` that returns the config or `None`

### Phase 2: Zoho People API Client
3. Create `app/hrms/zoho_people.py` — thin wrapper for Zoho People REST API: OAuth2 token refresh + fetch leave balance by employee email
4. Define a base interface (`app/hrms/base.py`) so other HRMS providers can be plugged in later

### Phase 3: LLM Tool Calling in Chat Engine
5. Define tool schemas (OpenAI function-calling format) for leave queries (e.g. `get_leave_balance`)
6. Update `ask()` in `app/chat_engine.py` to conditionally attach tools when client has HRMS, and handle the tool-call agentic loop (LLM requests tool → execute → feed result back → final answer)
7. Wire tool execution to the Zoho client, resolving employee via their authenticated email

### Phase 4: Verification
8. End-to-end test: "how many leaves do I have?" for a Zoho-configured client → real data
9. Verify non-HRMS clients get a graceful "not available" response
10. Unit tests for Zoho client and tool-calling loop

**Relevant files**
- `clients.json` — add optional `hrms` config block per client
- `app/clients.py` — add `get_hrms_config()` helper
- `app/chat_engine.py` — add tool schemas + agentic tool-call loop in `ask()`
- `app/hrms/zoho_people.py` (new) — Zoho People API wrapper
- `app/hrms/base.py` (new) — base HRMS interface

**Decisions**
- Employee identified by their authenticated email (already in session state)
- Tool schemas only injected when client has HRMS configured → zero impact on non-HRMS clients
- Groq SDK already supports OpenAI-compatible function calling — no framework change needed
- Zoho credentials storage approach (env vars vs config) to be decided in detail phase
