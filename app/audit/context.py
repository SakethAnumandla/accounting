from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class RequestAuditContext:
    request_id: str | None = None
    ip_address: str | None = None
    user_id: int | None = None


_default_context = RequestAuditContext()
_audit_context: ContextVar[RequestAuditContext] = ContextVar(
    "audit_context",
    default=_default_context,
)


def get_request_context() -> RequestAuditContext:
    return _audit_context.get()


def bind_request_context(context: RequestAuditContext):
    return _audit_context.set(context)


def reset_request_context(token) -> None:
    _audit_context.reset(token)
