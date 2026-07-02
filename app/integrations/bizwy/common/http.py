from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.logger import get_logger
from app.integrations.bizwy.common.exceptions import (
    APIConnectionException,
    APIRequestException,
)
from app.integrations.bizwy.config import bizwy_settings
from app.integrations.bizwy.constants import DEFAULT_HEADERS

logger = get_logger(__name__)

_RETRYABLE_EXCEPTIONS = (
    httpx.TimeoutException,
    httpx.NetworkError,
    httpx.RemoteProtocolError,
)


class HttpClient:
    """HTTP wrapper providing retry, timeout, logging, and error handling."""

    def __init__(
        self,
        base_url: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        self.base_url = (base_url or bizwy_settings.api_base_url).rstrip("/")
        self.timeout = timeout or float(bizwy_settings.timeout)
        self.max_retries = max_retries or bizwy_settings.max_retries

    def _build_url(self, path: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            return path
        return f"{self.base_url}/{path.lstrip('/')}"

    def _default_headers(self, headers: dict[str, str] | None) -> dict[str, str]:
        merged = dict(DEFAULT_HEADERS)
        if headers:
            merged.update(headers)
        return merged

    def _log_retry(self, retry_state) -> None:
        logger.warning(
            "Bizwy API retry attempt %s",
            retry_state.attempt_number,
        )

    def _execute(self, request: httpx.Request) -> httpx.Response:
        logger.info(
            "Bizwy API request started: %s %s",
            request.method,
            request.url,
        )
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.send(request)
        except _RETRYABLE_EXCEPTIONS as exc:
            logger.error(
                "Bizwy API request failed: %s %s",
                request.method,
                request.url,
            )
            raise APIConnectionException(str(exc)) from exc
        except httpx.HTTPError as exc:
            logger.error(
                "Bizwy API request failed: %s %s",
                request.method,
                request.url,
            )
            raise APIConnectionException(str(exc)) from exc

        logger.info(
            "Bizwy API request completed: %s %s status=%s",
            request.method,
            request.url,
            response.status_code,
        )
        return response

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | list[Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any] | list[Any]:
        url = self._build_url(path)
        request = httpx.Request(
            method=method.upper(),
            url=url,
            params=params,
            json=json,
            headers=self._default_headers(headers),
        )

        @retry(
            retry=retry_if_exception_type(APIConnectionException),
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=1, max=10),
            before_sleep=self._log_retry,
            reraise=True,
        )
        def _send_with_retry() -> httpx.Response:
            return self._execute(request)

        response = _send_with_retry()
        return self._parse_response(response)

    def _parse_response(
        self,
        response: httpx.Response,
    ) -> dict[str, Any] | list[Any]:
        if response.status_code >= 400:
            detail = self._extract_error_detail(response)
            raise APIRequestException(
                f"{detail} (HTTP {response.status_code})"
            )

        if not response.content:
            return {}

        try:
            return response.json()
        except ValueError as exc:
            raise APIRequestException(
                f"Bizwy API returned a non-JSON response (HTTP {response.status_code})."
            ) from exc

    @staticmethod
    def _extract_error_detail(response: httpx.Response) -> str:
        try:
            payload = response.json()
        except ValueError:
            return f"Bizwy API error (HTTP {response.status_code})."

        if isinstance(payload, dict):
            for key in ("message", "detail", "error"):
                value = payload.get(key)
                if value:
                    return str(value)
            errors = payload.get("errors")
            if errors:
                return str(errors)

        return f"Bizwy API error (HTTP {response.status_code})."

    def get(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any] | list[Any]:
        return self.request("GET", path, params=params, headers=headers)

    def post(
        self,
        path: str,
        *,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any] | list[Any]:
        return self.request("POST", path, json=json, params=params, headers=headers)

    def put(
        self,
        path: str,
        *,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any] | list[Any]:
        return self.request("PUT", path, json=json, params=params, headers=headers)

    def patch(
        self,
        path: str,
        *,
        json: dict[str, Any] | list[Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any] | list[Any]:
        return self.request("PATCH", path, json=json, params=params, headers=headers)

    def delete(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any] | list[Any]:
        return self.request("DELETE", path, params=params, headers=headers)
