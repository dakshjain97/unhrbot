from __future__ import annotations

from abc import ABC, abstractmethod


class HRMSClient(ABC):
    """Abstract base class for HRMS provider adapters."""

    @abstractmethod
    def get_leave_balance(self, employee_email: str) -> list[dict]:
        """
        Return leave balances for the given employee.

        Each item in the returned list should have at minimum:
          - leave_type (str)
          - balance (float | int)
          - unit (str)  e.g. "days"

        Raises RuntimeError on API or auth failure.
        """
