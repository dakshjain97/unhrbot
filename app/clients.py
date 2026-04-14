from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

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


def get_hrms_config(client_id: str) -> dict | None:
    """Return the hrms config dict for the given client, or None if not configured.

    Secrets (client_secret, refresh_token) are loaded from environment variables:
      {CLIENT_ID_UPPER}_ZOHO_CLIENT_SECRET
      {CLIENT_ID_UPPER}_ZOHO_REFRESH_TOKEN
    """
    clients = load_clients()
    config = clients.get(client_id, {}).get("hrms", None)
    if config is None:
        return None

    prefix = client_id.upper()
    client_secret = os.environ.get(f"{prefix}_ZOHO_CLIENT_SECRET")
    refresh_token = os.environ.get(f"{prefix}_ZOHO_REFRESH_TOKEN")

    if not client_secret or not refresh_token:
        raise RuntimeError(
            f"Missing HRMS secrets for client '{client_id}'. "
            f"Set {prefix}_ZOHO_CLIENT_SECRET and {prefix}_ZOHO_REFRESH_TOKEN in .env"
        )

    return {**config, "client_secret": client_secret, "refresh_token": refresh_token}
