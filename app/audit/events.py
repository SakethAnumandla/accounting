from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


class AuditModule:
    CHART = "chart_of_accounts"
    JOURNAL = "journals"
    LEDGER = "ledger"
    ATTACHMENT = "attachments"
    REPORT = "reports"
    AUDIT = "audit"


class AuditAction:
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    POST = "POST"
    REVERSE = "REVERSE"
    UPLOAD = "UPLOAD"
    DOWNLOAD = "DOWNLOAD"
    EXPORT_PDF = "EXPORT_PDF"
    EXPORT_EXCEL = "EXPORT_EXCEL"
    EXPORT_CSV = "EXPORT_CSV"


class AuditEntity:
    CHART_OF_ACCOUNT = "ChartOfAccount"
    JOURNAL_ENTRY = "JournalEntry"
    GENERAL_LEDGER = "GeneralLedger"
    FILE_ATTACHMENT = "FileAttachment"
    REPORT = "Report"
    AUDIT_LOG = "AuditLog"


@dataclass
class AuditSpec:
    module: str
    action: str
    entity: str
    description: str | Callable[[Any], str] = ""
    before: dict[str, Any] | None = None
    record_id: int | None = None
    record_id_attr: str = "id"
    snapshot: Callable[[Any], dict[str, Any]] | None = None
    extra_new_values: dict[str, Any] | None = None
    extra_old_values: dict[str, Any] | None = None

    def resolve_record_id(self, result: Any) -> int:
        if self.record_id is not None:
            return self.record_id
        if result is None:
            raise ValueError("Audit record_id is required when result is None.")
        if isinstance(result, dict) and "id" in result:
            return int(result["id"])
        return int(getattr(result, self.record_id_attr))

    def resolve_description(self, result: Any) -> str:
        if callable(self.description):
            return self.description(result)
        return self.description


def chart_created(result: Any) -> AuditSpec:
    from app.audit.serializers import chart_of_account_snapshot

    return AuditSpec(
        module=AuditModule.CHART,
        action=AuditAction.CREATE,
        entity=AuditEntity.CHART_OF_ACCOUNT,
        description=lambda r: f"Created account {r.account_code}.",
        snapshot=chart_of_account_snapshot,
    )


def chart_updated(before: dict[str, Any]) -> AuditSpec:
    from app.audit.serializers import chart_of_account_snapshot

    return AuditSpec(
        module=AuditModule.CHART,
        action=AuditAction.UPDATE,
        entity=AuditEntity.CHART_OF_ACCOUNT,
        description=lambda r: f"Updated account {r.account_code}.",
        before=before,
        snapshot=chart_of_account_snapshot,
    )


def chart_deleted(account_id: int, before: dict[str, Any]) -> AuditSpec:
    return AuditSpec(
        module=AuditModule.CHART,
        action=AuditAction.DELETE,
        entity=AuditEntity.CHART_OF_ACCOUNT,
        description=f"Deleted account {before.get('account_code', account_id)}.",
        record_id=account_id,
        before=before,
    )


def journal_created(result: Any) -> AuditSpec:
    from app.audit.serializers import journal_snapshot

    return AuditSpec(
        module=AuditModule.JOURNAL,
        action=AuditAction.CREATE,
        entity=AuditEntity.JOURNAL_ENTRY,
        description=lambda r: f"Created journal {r.journal_number}.",
        snapshot=journal_snapshot,
    )


def journal_updated(before: dict[str, Any]) -> AuditSpec:
    from app.audit.serializers import journal_snapshot

    return AuditSpec(
        module=AuditModule.JOURNAL,
        action=AuditAction.UPDATE,
        entity=AuditEntity.JOURNAL_ENTRY,
        description=lambda r: f"Updated journal {r.journal_number}.",
        before=before,
        snapshot=journal_snapshot,
    )


def journal_deleted(journal_id: int, before: dict[str, Any]) -> AuditSpec:
    return AuditSpec(
        module=AuditModule.JOURNAL,
        action=AuditAction.DELETE,
        entity=AuditEntity.JOURNAL_ENTRY,
        description=f"Deleted journal {before.get('journal_number', journal_id)}.",
        record_id=journal_id,
        before=before,
    )


def journal_posted(result: Any) -> AuditSpec:
    return AuditSpec(
        module=AuditModule.JOURNAL,
        action=AuditAction.POST,
        entity=AuditEntity.JOURNAL_ENTRY,
        description=lambda r: f"Posted journal {r.journal_number}.",
        snapshot=lambda r: {
            "status": r.status.value,
            "posted_at": str(r.posted_at),
        },
    )


def ledger_posted(result: Any) -> AuditSpec:
    return AuditSpec(
        module=AuditModule.LEDGER,
        action=AuditAction.POST,
        entity=AuditEntity.GENERAL_LEDGER,
        description=lambda r: f"Ledger entries created for journal {r.journal_number}.",
        snapshot=lambda r: {
            "journal_id": r.id,
            "journal_number": r.journal_number,
            "total_debit": str(r.total_debit),
            "total_credit": str(r.total_credit),
        },
    )


def journal_reversed(original_journal_id: int, result: Any) -> AuditSpec:
    return AuditSpec(
        module=AuditModule.JOURNAL,
        action=AuditAction.REVERSE,
        entity=AuditEntity.JOURNAL_ENTRY,
        description=lambda r: f"Reversed journal into {r.journal_number}.",
        extra_new_values={
            "reversal_of": original_journal_id,
            "journal_number": result.journal_number,
        },
    )


def ledger_reversed(original_journal_id: int, result: Any) -> AuditSpec:
    return AuditSpec(
        module=AuditModule.LEDGER,
        action=AuditAction.REVERSE,
        entity=AuditEntity.GENERAL_LEDGER,
        description=lambda r: (
            f"Ledger reversal entries created for journal {r.journal_number}."
        ),
        extra_new_values={
            "reversal_of": original_journal_id,
            "journal_number": result.journal_number,
        },
    )


def attachment_uploaded(result: Any) -> AuditSpec:
    from app.audit.serializers import attachment_snapshot

    return AuditSpec(
        module=AuditModule.ATTACHMENT,
        action=AuditAction.UPLOAD,
        entity=AuditEntity.FILE_ATTACHMENT,
        description=lambda r: f"Uploaded file {r.file_name}.",
        snapshot=attachment_snapshot,
    )


def attachment_deleted(attachment_id: int, before: dict[str, Any]) -> AuditSpec:
    return AuditSpec(
        module=AuditModule.ATTACHMENT,
        action=AuditAction.DELETE,
        entity=AuditEntity.FILE_ATTACHMENT,
        description=f"Deleted attachment {before.get('file_name', attachment_id)}.",
        record_id=attachment_id,
        before=before,
    )


def report_exported(
    report_name: str,
    export_format: str,
) -> AuditSpec:
    action_map = {
        "pdf": AuditAction.EXPORT_PDF,
        "excel": AuditAction.EXPORT_EXCEL,
        "csv": AuditAction.EXPORT_CSV,
    }
    return AuditSpec(
        module=AuditModule.REPORT,
        action=action_map[export_format],
        entity=AuditEntity.REPORT,
        description=f"Exported {report_name} report as {export_format.upper()}.",
        record_id=0,
        extra_new_values={"report_name": report_name, "format": export_format},
    )
