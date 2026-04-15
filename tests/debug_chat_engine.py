"""Run chat_engine.ask in debugger mode without CLI arguments.

How to use in VS Code:
1. Edit the DEBUG_CONFIG values below.
2. Set breakpoints in this file and app/chat_engine.py.
3. Run "Python: Current File" (F5) and step through execution.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.chat_engine import ask
from app.clients import get_client_name, get_hrms_config, resolve_client_id


# Edit these values before pressing F5.
DEBUG_CONFIG = {
    "email": "dakshjain97@gmail.com",
    "client_id": None,
    "interactive": False,
    "use_hrms": True,
    "query": "what is my leave balance?",
    "queries": [
        "What is leave policy?",
        "How many leaves do I have?",
    ],
}


def resolve_client(email: str, client_id_override: str | None) -> tuple[str, str]:
    client_id = client_id_override or resolve_client_id(email)
    if not client_id:
        raise ValueError(
            "Could not resolve client from email domain. Pass --client-id explicitly."
        )
    client_name = get_client_name(client_id)
    return client_id, client_name


def run_turn(
    query: str,
    client_id: str,
    client_name: str,
    employee_email: str,
    conversation_history: list[dict],
    use_hrms: bool,
) -> dict:
    hrms_config = get_hrms_config(client_id) if use_hrms else None
    return ask(
        query=query,
        client_id=client_id,
        client_name=client_name,
        conversation_history=conversation_history,
        employee_email=employee_email,
        hrms_config=hrms_config,
    )


def main() -> None:
    email = DEBUG_CONFIG["email"]
    client_id, client_name = resolve_client(email, DEBUG_CONFIG["client_id"])
    use_hrms = DEBUG_CONFIG["use_hrms"]
    conversation_history: list[dict] = []

    print(f"Client: {client_id} ({client_name})")
    print(f"Email: {email}")
    print(f"HRMS tools enabled: {use_hrms}")

    if not DEBUG_CONFIG["interactive"]:
        query = DEBUG_CONFIG["query"]
        result = run_turn(
            query=query,
            client_id=client_id,
            client_name=client_name,
            employee_email=email,
            conversation_history=conversation_history,
            use_hrms=use_hrms,
        )
        print("\nAssistant:", result["answer"])
        print("Sources:", result["sources"])
        print("Chunks used:", result["chunks_used"])
        return

    print("\nStep-through mode started using DEBUG_CONFIG['queries'].\n")
    for query in DEBUG_CONFIG["queries"]:
        query = str(query).strip()
        if not query:
            continue
        print(f"You: {query}")

        result = run_turn(
            query=query,
            client_id=client_id,
            client_name=client_name,
            employee_email=email,
            conversation_history=conversation_history,
            use_hrms=use_hrms,
        )

        conversation_history = result["history"]
        print("\nAssistant:", result["answer"])
        print("Sources:", result["sources"])
        print("Chunks used:", result["chunks_used"])
        print("History messages:", len(conversation_history))
        print()


if __name__ == "__main__":
    main()