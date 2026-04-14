from __future__ import annotations

from app.hrms.base import HRMSClient
from app.hrms.zoho_people import ZohoPeopleClient

_REGISTRY: dict[str, type[HRMSClient]] = {
    "zoho_people": ZohoPeopleClient,
}


def get_hrms_client(config: dict) -> HRMSClient:
    """Instantiate and return the correct HRMS adapter based on config['provider']."""
    provider = config.get("provider")
    cls = _REGISTRY.get(provider)
    if cls is None:
        raise ValueError(
            f"Unsupported HRMS provider: '{provider}'. "
            f"Supported providers: {list(_REGISTRY)}"
        )
    return cls(config)
