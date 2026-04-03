from __future__ import annotations

import json
from pathlib import Path

_CLIENTS_FILE = Path(__file__).resolve().parent.parent / "clients.json"


def load_clients() -> dict:
    with open(_CLIENTS_FILE) as f:
        return json.load(f)


def resolve_client_id(email: str) -> str | None:
    """Return client_id for the given email domain, or None if not found."""
    domain = email.strip().lower().split("@")[-1]
    clients = load_clients()
    for client_id, info in clients.items():
        if domain in info["domains"]:
            return client_id
    return None


def get_client_name(client_id: str) -> str:
    clients = load_clients()
    return clients.get(client_id, {}).get("name", client_id)
