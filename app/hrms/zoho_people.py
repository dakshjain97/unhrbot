from __future__ import annotations

import time
import requests

from app.hrms.base import HRMSClient

def _derive_accounts_url(base_url: str) -> str:
    """Derive the accounts domain from the people API base_url data center."""
    if "zoho.in" in base_url:
        return "https://accounts.zoho.in/oauth/v2/token"
    if "zoho.eu" in base_url:
        return "https://accounts.zoho.eu/oauth/v2/token"
    if "zoho.com.au" in base_url:
        return "https://accounts.zoho.com.au/oauth/v2/token"
    return "https://accounts.zoho.com/oauth/v2/token"


class ZohoPeopleClient(HRMSClient):
    """HRMS adapter for Zoho People REST API."""

    def __init__(self, config: dict) -> None:
        self._client_id = config["client_id"]
        self._client_secret = config["client_secret"]
        self._refresh_token = config["refresh_token"]
        self._base_url = config["base_url"].rstrip("/")
        self._token_url = _derive_accounts_url(self._base_url)

        self._access_token: str | None = None
        self._token_expires_at: float = 0.0

    def _ensure_token(self) -> None:
        if self._access_token and time.time() < self._token_expires_at - 60:
            return

        response = requests.post(
            self._token_url,
            data={
                "grant_type": "refresh_token",
                "client_id": self._client_id,
                "client_secret": self._client_secret,
                "refresh_token": self._refresh_token,
            },
            timeout=10,
        )

        if response.status_code != 200:
            raise RuntimeError(
                f"Zoho token refresh failed: {response.status_code} {response.text}"
            )

        data = response.json()
        if "access_token" not in data:
            raise RuntimeError(f"Zoho token refresh returned no access_token: {data}")

        self._access_token = data["access_token"]
        self._token_expires_at = time.time() + int(data.get("expires_in", 3600))

    def get_leave_balance(self, employee_email: str) -> list[dict]:
        self._ensure_token()

        response = requests.get(
            f"{self._base_url}/leave/getLeaveTypeDetails",
            headers={"Authorization": f"Zoho-oauthtoken {self._access_token}"},
            params={"userId": employee_email},
            timeout=10,
        )

        if response.status_code != 200:
            raise RuntimeError(
                f"Zoho get_leave_balance failed: {response.status_code} {response.text}"
            )

        data = response.json()
        leave_details = data.get("response", {}).get("result", [])

        balances = []
        for entry in leave_details:
            balances.append(
                {
                    "leave_type": entry.get("Name", "Unknown"),
                    "balance": entry.get("BalanceCount", 0),
                    "used": entry.get("AvailedCount", 0),
                    "unit": entry.get("Unit", "days").lower(),
                }
            )

        return balances
