from typing import Any

from app.models.chart_of_account import ChartOfAccount
from app.models.file_attachment import FileAttachment
from app.models.journal import JournalEntry


def chart_of_account_snapshot(account: ChartOfAccount) -> dict[str, Any]:
    return {
        "account_code": account.account_code,
        "account_name": account.account_name,
        "description": account.description,
        "account_type": account.account_type.value,
        "normal_balance": account.normal_balance.value,
        "parent_account_id": account.parent_account_id,
        "level": account.level,
        "allow_posting": account.allow_posting,
        "is_active": account.is_active,
        "status": account.status.value,
        "cash_flow_category": account.cash_flow_category.value,
    }


def journal_snapshot(journal: JournalEntry) -> dict[str, Any]:
    return {
        "journal_number": journal.journal_number,
        "journal_date": str(journal.journal_date),
        "reference_number": journal.reference_number,
        "source_type": journal.source_type,
        "source_id": journal.source_id,
        "narration": journal.narration,
        "status": journal.status.value,
        "entry_type": journal.entry_type.value,
        "total_debit": str(journal.total_debit),
        "total_credit": str(journal.total_credit),
        "is_reversed": journal.is_reversed,
        "posted_at": str(journal.posted_at) if journal.posted_at else None,
    }


def attachment_snapshot(attachment: FileAttachment) -> dict[str, Any]:
    return {
        "journal_id": attachment.journal_id,
        "file_name": attachment.file_name,
        "original_name": attachment.original_name,
        "file_size": attachment.file_size,
        "mime_type": attachment.mime_type,
    }
