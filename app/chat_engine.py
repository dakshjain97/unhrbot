from __future__ import annotations

import json

from groq import Groq

from app.config import settings
from app.retriever import retrieve
from app.hrms.registry import get_hrms_client

_client: Groq | None = None

SYSTEM_PROMPT = """You are an HR assistant for {client_name}. \
Your job is to answer employee questions accurately and helpfully, \
based strictly on the HR documents and policies provided in the context below.

Guidelines:
- Only answer based on the provided context. If the answer is not in the context, \
say "I don't have information about that in the current HR documents."
- Be clear, concise, and professional.
- If referencing a specific policy, mention the document name.
- Never make up policies or rules that are not in the context.
- When leave balance data is available from the HRMS tool, use it directly to answer \
leave-related questions instead of looking it up in documents.

--- HR Document Context ---
{context}
---------------------------"""

LEAVE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_leave_balance",
            "description": (
                "Fetch the current leave balance for the authenticated employee "
                "from the HRMS. Use this when the employee asks about their remaining "
                "leaves, leave balances, or how many leaves they have."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    }
]


def _get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=settings.groq_api_key)
    return _client


def _build_context(chunks: list[dict]) -> str:
    """
    Format all retrieved chunks into a numbered context block.
    enumerate(chunks, 1) starts numbering at 1 (cosmetic only — all k chunks are included).
    """
    parts = []
    for chunk_num, chunk in enumerate(chunks, 1):  # 1 = start label at [1] not [0]
        parts.append(f"[{chunk_num}] (Source: {chunk['source']})\n{chunk['text']}")
    return "\n\n".join(parts)


def _trim_history(history: list[dict], max_pairs: int) -> list[dict]:
    """
    Keep only the last N question-answer pairs from conversation history.
    history is a flat list of {role: user/assistant, content: str} dicts.
    Each pair = 2 messages (user + assistant), so we keep last max_pairs*2 messages.
    """
    max_messages = max_pairs * 2
    return history[-max_messages:] if len(history) > max_messages else history


def ask(
    query: str,
    client_id: str,
    client_name: str,
    conversation_history: list[dict],
    employee_email: str | None = None,
    hrms_config: dict | None = None,
) -> dict:
    """
    Run a RAG query against ChromaDB and get an answer from Groq (Llama 3.3 70B).

    Args:
        query: The employee's current question.
        client_id: Used to filter ChromaDB to only this client's documents.
        client_name: Used in the system prompt for personalisation.
        conversation_history: Flat list of prior {role, content} messages this session.
        employee_email: Authenticated employee's email — used for HRMS tool calls.
        hrms_config: Client's HRMS config dict from clients.json, or None if not configured.

    Returns:
        {answer: str, sources: list[str], chunks_used: int}
    """
    # 1. Retrieve top_k relevant chunks — filtered to this client's docs only
    chunks = retrieve(query, client_id)

    # 2. Build system prompt with all retrieved chunks injected as context
    context = _build_context(chunks)
    system = SYSTEM_PROMPT.format(client_name=client_name, context=context)

    # 3. Trim history to last N pairs (sliding window) to control token usage
    trimmed_history = _trim_history(
        conversation_history, settings.conversation_history_pairs
    )

    # 4. Groq uses OpenAI-compatible format: system prompt goes as first message
    messages = (
        [{"role": "system", "content": system}]
        + trimmed_history
        + [{"role": "user", "content": query}]
    )

    # 5. Attach leave tools only when client has HRMS configured
    tools = LEAVE_TOOLS if hrms_config else None

    # 6. Call Groq — with or without tools depending on client config
    response = _get_client().chat.completions.create(
        model=settings.groq_model,
        messages=messages,
        max_tokens=1024,
        temperature=0.2,
        tools=tools,
        tool_choice="auto" if tools else None,
    )

    choice = response.choices[0]

    # 7. Agentic tool-call loop: handle tool requests from the LLM
    if choice.finish_reason == "tool_calls" and choice.message.tool_calls:
        messages.append(choice.message)  # append assistant's tool_call message

        for tool_call in choice.message.tool_calls:
            if tool_call.function.name == "get_leave_balance":
                try:
                    hrms_client = get_hrms_client(hrms_config)
                    result = hrms_client.get_leave_balance(employee_email)
                    tool_content = json.dumps(result)
                except Exception as exc:
                    tool_content = json.dumps({"error": str(exc)})

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_content,
                    }
                )

        # Re-call LLM with tool results to get the final natural language answer
        response = _get_client().chat.completions.create(
            model=settings.groq_model,
            messages=messages,
            max_tokens=1024,
            temperature=0.2,
        )
        choice = response.choices[0]

    answer = choice.message.content
    sources = list({chunk["source"] for chunk in chunks})  # deduplicated source filenames

    # Strip system message before returning — caller stores this as next turn's history
    outgoing_history = [m for m in messages if (m.get("role") if isinstance(m, dict) else getattr(m, "role", None)) != "system"]

    return {
        "answer": answer,
        "sources": sources,
        "chunks_used": len(chunks),
        "history": outgoing_history,
    }
