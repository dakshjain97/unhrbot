"""
Pytest tests for Phase 2 (HRMS adapters) and Phase 3 (tool-call loop in chat engine).

Run with:  pytest tests/test_hrms.py -v
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import os

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.clients import get_hrms_config
from app.hrms.base import HRMSClient
from app.hrms.registry import get_hrms_client
from app.hrms.zoho_people import ZohoPeopleClient


@pytest.fixture(autouse=True)
def zoho_env_secrets(monkeypatch):
    monkeypatch.setenv("UNHR_ZOHO_CLIENT_SECRET", "test_client_secret")
    monkeypatch.setenv("UNHR_ZOHO_REFRESH_TOKEN", "test_refresh_token")


# ── Phase 1: get_hrms_config ─────────────────────────────────────────────────

def test_get_hrms_config_returns_config_for_configured_client():
    cfg = get_hrms_config("unhr")
    assert cfg is not None
    assert cfg["provider"] == "zoho_people"
    assert "client_id" in cfg
    assert "client_secret" in cfg
    assert "refresh_token" in cfg
    assert "base_url" in cfg


def test_get_hrms_config_returns_none_for_unconfigured_client():
    assert get_hrms_config("ppi") is None


def test_get_hrms_config_returns_none_for_unknown_client():
    assert get_hrms_config("nonexistent") is None


# ── Phase 2a: registry ───────────────────────────────────────────────────────

def test_registry_returns_zoho_people_client():
    cfg = get_hrms_config("unhr")
    client = get_hrms_client(cfg)
    assert isinstance(client, ZohoPeopleClient)


def test_registry_raises_for_unsupported_provider():
    with pytest.raises(ValueError, match="Unsupported HRMS provider"):
        get_hrms_client({"provider": "unknown_hrms"})


def test_zoho_people_client_extends_base():
    assert issubclass(ZohoPeopleClient, HRMSClient)


# ── Phase 2b: ZohoPeopleClient ───────────────────────────────────────────────

_SAMPLE_CONFIG = {
    "provider": "zoho_people",
    "client_id": "test_client_id",
    "client_secret": "test_client_secret",
    "refresh_token": "test_refresh_token",
    "base_url": "https://people.zoho.com/people/api",
}

_ZOHO_LEAVE_RESPONSE = {
    "response": {
        "result": [
            {"Name": "Annual Leave", "BalanceCount": "12.0", "AvailedCount": 3, "Unit": "Days"},
            {"Name": "Sick Leave", "BalanceCount": "6.0", "AvailedCount": 1, "Unit": "Days"},
        ]
    }
}


@patch("app.hrms.zoho_people.requests.post")
@patch("app.hrms.zoho_people.requests.get")
def test_get_leave_balance_returns_normalized_data(mock_get, mock_post):
    mock_post.return_value = MagicMock(
        status_code=200,
        json=lambda: {"access_token": "tok_abc", "expires_in": 3600},
    )
    mock_get.return_value = MagicMock(
        status_code=200,
        json=lambda: _ZOHO_LEAVE_RESPONSE,
    )

    client = ZohoPeopleClient(_SAMPLE_CONFIG)
    balances = client.get_leave_balance("employee@example.com")

    assert len(balances) == 2
    assert balances[0] == {"leave_type": "Annual Leave", "balance": "12.0", "used": 3, "unit": "days"}
    assert balances[1] == {"leave_type": "Sick Leave", "balance": "6.0", "used": 1, "unit": "days"}


@patch("app.hrms.zoho_people.requests.post")
def test_token_refresh_failure_raises(mock_post):
    mock_post.return_value = MagicMock(status_code=401, text="Unauthorized")
    client = ZohoPeopleClient(_SAMPLE_CONFIG)
    with pytest.raises(RuntimeError, match="Zoho token refresh failed"):
        client.get_leave_balance("employee@example.com")


@patch("app.hrms.zoho_people.requests.post")
@patch("app.hrms.zoho_people.requests.get")
def test_get_leave_balance_api_failure_raises(mock_get, mock_post):
    mock_post.return_value = MagicMock(
        status_code=200,
        json=lambda: {"access_token": "tok_abc", "expires_in": 3600},
    )
    mock_get.return_value = MagicMock(status_code=500, text="Internal Server Error")

    client = ZohoPeopleClient(_SAMPLE_CONFIG)
    with pytest.raises(RuntimeError, match="Zoho get_leave_balance failed"):
        client.get_leave_balance("employee@example.com")


@patch("app.hrms.zoho_people.requests.post")
@patch("app.hrms.zoho_people.requests.get")
def test_token_reused_within_expiry(mock_get, mock_post):
    mock_post.return_value = MagicMock(
        status_code=200,
        json=lambda: {"access_token": "tok_abc", "expires_in": 3600},
    )
    mock_get.return_value = MagicMock(
        status_code=200,
        json=lambda: {"response": {"result": []}},
    )

    client = ZohoPeopleClient(_SAMPLE_CONFIG)
    client.get_leave_balance("a@b.com")
    client.get_leave_balance("a@b.com")

    assert mock_post.call_count == 1, "Token should be refreshed only once within expiry"


# ── Phase 3: ask() tool-call loop ────────────────────────────────────────────

def _make_tool_call_response(tool_call_id="tc_1"):
    tool_call = SimpleNamespace(
        id=tool_call_id,
        function=SimpleNamespace(name="get_leave_balance", arguments="{}"),
    )
    message = SimpleNamespace(
        tool_calls=[tool_call],
        content=None,
    )
    return SimpleNamespace(
        choices=[SimpleNamespace(finish_reason="tool_calls", message=message)]
    )


def _make_final_response(text="You have 12 days of Annual Leave remaining."):
    message = SimpleNamespace(tool_calls=None, content=text)
    return SimpleNamespace(
        choices=[SimpleNamespace(finish_reason="stop", message=message)]
    )


@patch("app.chat_engine.retrieve", return_value=[])
@patch("app.chat_engine.get_hrms_client")
@patch("app.chat_engine._get_client")
def test_ask_invokes_tool_when_hrms_configured(mock_groq, mock_registry, mock_retrieve):
    mock_hrms = MagicMock()
    mock_hrms.get_leave_balance.return_value = [
        {"leave_type": "Annual Leave", "balance": 12, "used": 3, "unit": "days"}
    ]
    mock_registry.return_value = mock_hrms

    groq_client = MagicMock()
    groq_client.chat.completions.create.side_effect = [
        _make_tool_call_response(),
        _make_final_response(),
    ]
    mock_groq.return_value = groq_client

    from app.chat_engine import ask

    result = ask(
        query="How many leaves do I have?",
        client_id="unhr",
        client_name="UNHR",
        conversation_history=[],
        employee_email="emp@gmail.com",
        hrms_config=_SAMPLE_CONFIG,
    )

    assert "12" in result["answer"] or "Annual Leave" in result["answer"]
    mock_hrms.get_leave_balance.assert_called_once_with("emp@gmail.com")
    assert groq_client.chat.completions.create.call_count == 2


@patch("app.chat_engine.retrieve", return_value=[])
@patch("app.chat_engine._get_client")
def test_ask_skips_tools_when_hrms_not_configured(mock_groq, mock_retrieve):
    groq_client = MagicMock()
    groq_client.chat.completions.create.return_value = _make_final_response(
        "I don't have information about that."
    )
    mock_groq.return_value = groq_client

    from app.chat_engine import ask

    result = ask(
        query="How many leaves do I have?",
        client_id="ppi",
        client_name="PPI",
        conversation_history=[],
        employee_email="emp@yahoo.co.in",
        hrms_config=None,
    )

    call_kwargs = groq_client.chat.completions.create.call_args
    assert call_kwargs.kwargs.get("tools") is None
    assert groq_client.chat.completions.create.call_count == 1


@patch("app.chat_engine.retrieve", return_value=[])
@patch("app.chat_engine.get_hrms_client")
@patch("app.chat_engine._get_client")
def test_ask_handles_hrms_error_gracefully(mock_groq, mock_registry, mock_retrieve):
    mock_registry.return_value = MagicMock(
        get_leave_balance=MagicMock(side_effect=RuntimeError("Zoho API down"))
    )

    groq_client = MagicMock()
    groq_client.chat.completions.create.side_effect = [
        _make_tool_call_response(),
        _make_final_response("Sorry, I couldn't fetch your leave balance right now."),
    ]
    mock_groq.return_value = groq_client

    from app.chat_engine import ask

    result = ask(
        query="How many leaves do I have?",
        client_id="unhr",
        client_name="UNHR",
        conversation_history=[],
        employee_email="emp@gmail.com",
        hrms_config=_SAMPLE_CONFIG,
    )

    assert result["answer"] is not None
    tool_message = groq_client.chat.completions.create.call_args_list[1].kwargs["messages"]
    tool_content = next(
        m for m in tool_message
        if (m.get("role") if isinstance(m, dict) else getattr(m, "role", None)) == "tool"
    )
    content = tool_content["content"] if isinstance(tool_content, dict) else tool_content.content
    assert "error" in json.loads(content)
