"""
Bizwy HTTP Client

All communication with Bizwy APIs must go through this client.
"""

from __future__ import annotations

from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.integrations.bizwy.config import bizwy_settings
from app.integrations.bizwy.common.exceptions import (
    APIConnectionException,
    APIRequestException,
)


class BizwyClient:
    """
    Central HTTP client for all Bizwy integrations.

    Expense
    Orders
    Wallet
    Inventory
    Payroll

    Everything uses this client.
    """

    def __init__(self) -> None:
        self.base_url = bizwy_settings.api_base_url
        self.timeout = bizwy_settings.timeout

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if bizwy_settings.api_key:
            headers["Authorization"] = f"Bearer {bizwy_settings.api_key}"
            headers["X-API-Key"] = bizwy_settings.api_key

        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
            headers=headers,
        )

    def _default_params(self) -> dict[str, Any]:
        return {
            "user_id": bizwy_settings.user_id,
            "company_id": bizwy_settings.company_id,
        }

    def _merge_params(
        self,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        merged = self._default_params()
        if params:
            merged.update(params)
        return merged

    @retry(
        stop=stop_after_attempt(bizwy_settings.max_retries),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
        reraise=True,
    )
    def get(
        self,
        endpoint: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any] | list[Any]:

        try:
            response = self.client.get(
                endpoint,
                params=self._merge_params(params),
            )

            response.raise_for_status()

            return response.json()

        except httpx.ConnectError as exc:
            raise APIConnectionException() from exc

        except httpx.HTTPStatusError as exc:
            raise APIRequestException(
                f"GET {endpoint} failed "
                f"({exc.response.status_code})"
            ) from exc

    @retry(
        stop=stop_after_attempt(bizwy_settings.max_retries),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
        reraise=True,
    )
    def post(
        self,
        endpoint: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any] | list[Any]:

        try:
            response = self.client.post(
                endpoint,
                json=payload,
            )

            response.raise_for_status()

            return response.json()

        except httpx.ConnectError as exc:
            raise APIConnectionException() from exc

        except httpx.HTTPStatusError as exc:
            raise APIRequestException(
                f"POST {endpoint} failed "
                f"({exc.response.status_code})"
            ) from exc

    def close(self) -> None:
        self.client.close()
