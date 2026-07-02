from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import get_logger
from app.integrations.bizwy.common.exceptions import SyncException
from app.integrations.bizwy.constants import SyncMode, SyncStatus
from app.integrations.bizwy.sync.base_sync import BaseSync

logger = get_logger(__name__)


class SyncManager:
    """
    Coordinates manual, scheduled, and future webhook-driven sync operations.
    """

    def __init__(self) -> None:
        self._handlers: dict[str, BaseSync] = {}
        self.logger = get_logger(self.__class__.__name__)

    def register(self, handler: BaseSync) -> None:
        self._handlers[handler.module] = handler
        self.logger.info("Registered sync handler for module: %s", handler.module)

    def unregister(self, module: str) -> None:
        self._handlers.pop(module, None)
        self.logger.info("Unregistered sync handler for module: %s", module)

    def get_handler(self, module: str) -> BaseSync:
        handler = self._handlers.get(module)
        if handler is None:
            raise SyncException(
                f"No sync handler registered for module: {module}"
            )
        return handler

    def list_modules(self) -> list[str]:
        return sorted(self._handlers.keys())

    def run_manual_sync(
        self,
        db: Session,
        module: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        sync_params = dict(params or {})
        sync_params["mode"] = SyncMode.MANUAL.value
        return self._run_sync(db, module, sync_params)

    def run_scheduled_sync(
        self,
        db: Session,
        module: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        sync_params = dict(params or {})
        sync_params["mode"] = SyncMode.SCHEDULED.value
        return self._run_sync(db, module, sync_params)

    def run_webhook_sync(
        self,
        db: Session,
        module: str,
        *,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Entry point for future webhook-driven sync.
        Payload is passed through to the module sync handler.
        """
        sync_params = {"mode": SyncMode.WEBHOOK.value, "payload": payload or {}}
        return self._run_sync(db, module, sync_params)

    def run_all_scheduled(self, db: Session) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for module in self.list_modules():
            try:
                results.append(self.run_scheduled_sync(db, module))
            except SyncException as exc:
                results.append(
                    {
                        "module": module,
                        "status": SyncStatus.FAILED.value,
                        "processed": 0,
                        "failed": 0,
                        "errors": [exc.message],
                    }
                )
        return results

    def _run_sync(
        self,
        db: Session,
        module: str,
        params: dict[str, Any],
    ) -> dict[str, Any]:
        handler = self.get_handler(module)
        result = handler.run(db, params=params)
        if result.get("status") == SyncStatus.SUCCESS.value:
            self.logger.info("Sync succeeded for module: %s", module)
        else:
            self.logger.warning("Sync completed with failures for module: %s", module)
        return result
