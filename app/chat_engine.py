from __future__ import annotations

from groq import Groq

from app.config import settings
from app.retriever import retrieve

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

--- HR Document Context ---
{context}
---------------------------"""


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
) -> dict:
    """
    Run a RAG query against ChromaDB and get an answer from Groq (Llama 3.3 70B).

    Args:
        query: The employee's current question.
        client_id: Used to filter ChromaDB to only this client's documents.
        client_name: Used in the system prompt for personalisation.
        conversation_history: Flat list of prior {role, content} messages this session.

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

    # 5. Call Groq
    response = _get_client().chat.completions.create(
        model=settings.groq_model,
        messages=messages,
        max_tokens=1024,
        temperature=0.2,  # low temp for factual HR answers
    )

    answer = response.choices[0].message.content
    sources = list({chunk["source"] for chunk in chunks})  # deduplicated source filenames

    return {
        "answer": answer,
        "sources": sources,
        "chunks_used": len(chunks),
    }
