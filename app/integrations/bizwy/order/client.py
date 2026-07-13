"""
Bizwy Order Client

Communicates with the Bizwy business orders API (business.bizwy.in/v2).
NO accounting logic should exist here.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.integrations.bizwy.common.exceptions import (
    APIConnectionException,
    APIRequestException,
)
from app.integrations.bizwy.config import bizwy_settings
from app.integrations.bizwy.constants import (
    ORDER_CONFIRM_PATH,
    ORDER_HISTORY_PATH,
    ORDER_PLACE_PATH,
    ORDER_STATUS_COMPLETED,
    ORDER_STATUS_REFUNDED,
)
from app.integrations.bizwy.order.schemas import BizwyOrder, OrderList


def _normalize_order_id(order_id: str | int) -> str:
    return str(order_id).zfill(12)


class OrderClient:
    """HTTP client for Bizwy business order history + create APIs."""

    def __init__(self) -> None:
        self.base_url = bizwy_settings.orders_api_base_url.rstrip("/")
        self.timeout = bizwy_settings.timeout
        self.company_id = bizwy_settings.company_id
        self.user_id = bizwy_settings.user_id
        self.batch_size = bizwy_settings.sync_batch_size

        self._http = httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout,
            headers={"Accept": "application/json"},
        )

    def _post(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        try:
            response = self._http.post(path, data=payload, params=params)
            response.raise_for_status()
            body = response.json()
        except httpx.ConnectError as exc:
            raise APIConnectionException() from exc
        except httpx.HTTPStatusError as exc:
            raise APIRequestException(
                f"POST {path} failed ({exc.response.status_code})"
            ) from exc
        except ValueError as exc:
            raise APIRequestException(
                "Bizwy orders API returned a non-JSON response."
            ) from exc

        if body.get("error_flag"):
            message = body.get("error_message")
            if not message and body.get("errors"):
                message = str(body.get("errors"))
            raise APIRequestException(
                message or "Bizwy orders API returned an error."
            )
        return body

    def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            response = self._http.post(
                path,
                json=payload,
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                },
            )
            response.raise_for_status()
            body = response.json()
        except httpx.ConnectError as exc:
            raise APIConnectionException() from exc
        except httpx.HTTPStatusError as exc:
            detail = ""
            try:
                err = exc.response.json()
                detail = (
                    err.get("message")
                    or err.get("error_message")
                    or str(err.get("errors") or "")
                )
            except Exception:
                detail = exc.response.text[:200]
            raise APIRequestException(
                f"POST {path} failed ({exc.response.status_code})"
                + (f": {detail}" if detail else "")
            ) from exc
        except ValueError as exc:
            raise APIRequestException(
                "Bizwy orders API returned a non-JSON response."
            ) from exc

        if body.get("error_flag"):
            message = body.get("error_message")
            if not message and body.get("errors"):
                message = str(body.get("errors"))
            raise APIRequestException(
                message or "Bizwy order confirm failed."
            )
        if body.get("success") is False:
            raise APIRequestException(
                body.get("message") or "Bizwy order confirm failed."
            )
        return body

    def _parse_orders(self, body: dict[str, Any]) -> OrderList:
        raw_data = body.get("data")
        if isinstance(raw_data, dict):
            items = raw_data.get("orders") or []
        elif isinstance(raw_data, list):
            items = raw_data
        else:
            items = []
        return [BizwyOrder.model_validate(order) for order in items]

    @retry(
        stop=stop_after_attempt(bizwy_settings.max_retries),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
        reraise=True,
    )
    def get_orders(
        self,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> OrderList:
        body = self._post(
            ORDER_HISTORY_PATH,
            {
                "company_id": self.company_id,
                "order_status": [ORDER_STATUS_COMPLETED],
                "limit": limit or self.batch_size,
                "offset": offset,
            },
        )
        return self._parse_orders(body)

    @retry(
        stop=stop_after_attempt(bizwy_settings.max_retries),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
        reraise=True,
    )
    def get_order(self, order_id: str | int) -> BizwyOrder:
        body = self._post(
            ORDER_HISTORY_PATH,
            {
                "company_id": self.company_id,
                "order_id": _normalize_order_id(order_id),
                "order_status": [ORDER_STATUS_COMPLETED],
                "limit": 100,
                "offset": 0,
            },
        )
        orders = self._parse_orders(body)
        target = str(order_id).lstrip("0")
        for order in orders:
            if str(order.id).lstrip("0") == target:
                return order
        raise APIRequestException(f"Order {order_id} not found in Bizwy.")

    def get_refunded_orders(
        self,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> OrderList:
        body = self._post(
            ORDER_HISTORY_PATH,
            {
                "company_id": self.company_id,
                "order_status": [ORDER_STATUS_REFUNDED],
                "limit": limit or self.batch_size,
                "offset": offset,
            },
        )
        return self._parse_orders(body)

    def get_orders_between(
        self,
        from_date: date | str,
        to_date: date | str,
    ) -> OrderList:
        body = self._post(
            ORDER_HISTORY_PATH,
            {
                "company_id": self.company_id,
                "from_date": (
                    from_date.isoformat()
                    if isinstance(from_date, date)
                    else from_date
                ),
                "to_date": (
                    to_date.isoformat()
                    if isinstance(to_date, date)
                    else to_date
                ),
                "order_status": [ORDER_STATUS_COMPLETED],
            },
        )
        return self._parse_orders(body)

    def place_order(
        self,
        payload: dict[str, Any],
        *,
        user_id: int | None = None,
        company_id: int | None = None,
    ) -> dict[str, Any]:
        """
        Create/add-to-cart on Bizwy via placeOrderNew.php.

        Expected form fields (multipart or urlencoded):
        loggedin_user_id, company_id, branch_id, lob_id, customer_id,
        flag, product_id, product_quantity
        """
        uid = int(
            payload.get("loggedin_user_id")
            if payload.get("loggedin_user_id") is not None
            else (user_id if user_id is not None else self.user_id)
        )
        cid = int(
            payload.get("company_id")
            if payload.get("company_id") is not None
            else (company_id if company_id is not None else self.company_id)
        )
        customer_id = int(
            payload.get("customer_id")
            if payload.get("customer_id") is not None
            else uid
        )

        form: dict[str, Any] = {
            "loggedin_user_id": uid,
            "company_id": cid,
            "branch_id": int(
                payload.get("branch_id")
                if payload.get("branch_id") is not None
                else bizwy_settings.branch_id
            ),
            "lob_id": int(
                payload.get("lob_id")
                if payload.get("lob_id") is not None
                else bizwy_settings.lob_id
            ),
            "customer_id": customer_id,
            "flag": payload.get("flag") or "ADD",
            "product_id": int(payload["product_id"]),
            "product_quantity": int(payload.get("product_quantity") or 1),
        }

        return self._post(ORDER_PLACE_PATH, form)

    def confirm_order(
        self,
        payload: dict[str, Any],
        *,
        user_id: int | None = None,
        company_id: int | None = None,
    ) -> dict[str, Any]:
        """
        Confirm/complete a progress order via Laravel API.

        POST /notification/api/v1/order/confirm
        payment must be an object: {payment_mode_id, payment_reference?}
        """
        uid = int(
            payload.get("executive_id")
            if payload.get("executive_id") is not None
            else (user_id if user_id is not None else self.user_id)
        )
        cid = int(
            payload.get("company_id")
            if payload.get("company_id") is not None
            else (company_id if company_id is not None else self.company_id)
        )
        customer_id = int(
            payload.get("customer_id")
            if payload.get("customer_id") is not None
            else uid
        )
        order_id = int(payload["order_id"])
        payment_mode_id = int(payload.get("payment_mode_id") or 1)

        body: dict[str, Any] = {
            "company_id": cid,
            "branch_id": int(
                payload.get("branch_id")
                if payload.get("branch_id") is not None
                else bizwy_settings.branch_id
            ),
            "customer_id": customer_id,
            "executive_id": uid,
            "order_id": order_id,
            "lob_id": int(
                payload.get("lob_id")
                if payload.get("lob_id") is not None
                else bizwy_settings.lob_id
            ),
            "payment": {
                "payment_mode_id": payment_mode_id,
                "payment_reference": payload.get("payment_reference"),
            },
        }
        for optional in (
            "appointment_id",
            "loyalty_program_id",
            "loyalty_reward_id",
            "discount",
            "charges",
            "shipping",
            "custom_priced_items",
        ):
            if payload.get(optional) is not None:
                body[optional] = payload[optional]

        return self._post_json(ORDER_CONFIRM_PATH, body)

    def create_complete_order(
        self,
        payload: dict[str, Any],
        *,
        user_id: int | None = None,
        company_id: int | None = None,
    ) -> dict[str, Any]:
        """Add product to cart (placeOrderNew) then confirm (Laravel confirm)."""
        add_result = self.place_order(
            payload,
            user_id=user_id,
            company_id=company_id,
        )
        order_block = add_result.get("order") if isinstance(add_result, dict) else None
        order_id = None
        if isinstance(order_block, dict):
            order_id = order_block.get("order_id")
        if order_id is None:
            raise APIRequestException(
                "Bizwy placeOrderNew did not return an order_id."
            )

        confirm_payload = {
            **payload,
            "order_id": int(str(order_id).lstrip("0") or "0"),
            "executive_id": payload.get("executive_id")
            or payload.get("loggedin_user_id")
            or user_id,
        }
        confirm_result = self.confirm_order(
            confirm_payload,
            user_id=user_id,
            company_id=company_id,
        )
        return {
            "add": add_result,
            "confirm": confirm_result,
            "order_id": confirm_result.get("data", {}).get("order_id")
            if isinstance(confirm_result.get("data"), dict)
            else order_id,
        }

    def close(self) -> None:
        self._http.close()
