from datetime import datetime
from pathlib import Path
from typing import Any, Generator

from sqlalchemy.orm import Session

from app.core.config import settings
from app.reports.builders.balance_sheet_report import BalanceSheetReportBuilder
from app.reports.builders.cash_flow_report import CashFlowReportBuilder
from app.reports.builders.journal_report import JournalReportBuilder
from app.reports.builders.ledger_report import LedgerReportBuilder
from app.reports.builders.profit_loss_report import ProfitLossReportBuilder
from app.reports.builders.trial_balance_report import TrialBalanceReportBuilder
from app.reports.exporters.csv_exporter import CsvExporter
from app.reports.exporters.excel_exporter import ExcelExporter
from app.reports.exporters.pdf_exporter import PdfExporter
from app.reports.filters import UniversalReportFilter
from app.reports.formatter import format_report_period
from app.repositories.reports.report_query_repository import ReportQueryRepository
from app.schemas.reports.report import ReportMeta, ReportResult


REPORT_NAMES = {
    "journal": "Journal Report",
    "ledger": "Ledger Report",
    "trial-balance": "Trial Balance Report",
    "profit-loss": "Profit & Loss Report",
    "balance-sheet": "Balance Sheet Report",
    "cash-flow": "Cash Flow Report",
}


class ReportManager:

    def __init__(self, query_repository: ReportQueryRepository) -> None:
        self.query_repository = query_repository
        self.journal_builder = JournalReportBuilder(query_repository)
        self.ledger_builder = LedgerReportBuilder(query_repository)
        self.trial_balance_builder = TrialBalanceReportBuilder(query_repository)
        self.profit_loss_builder = ProfitLossReportBuilder(query_repository)
        self.balance_sheet_builder = BalanceSheetReportBuilder(query_repository)
        self.cash_flow_builder = CashFlowReportBuilder(query_repository)
        self.pdf_exporter = PdfExporter()
        self.excel_exporter = ExcelExporter()
        self.csv_exporter = CsvExporter()
        self.company_name = settings.APP_NAME

    def build_journal(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> ReportResult:
        data = self.journal_builder.build(db, filters)
        return self._wrap("journal", filters, data)

    def build_ledger(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> ReportResult:
        data = self.ledger_builder.build(db, filters)
        return self._wrap("ledger", filters, data)

    def build_trial_balance(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> ReportResult:
        data = self.trial_balance_builder.build(db, filters)
        return self._wrap("trial-balance", filters, data)

    def build_profit_loss(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> ReportResult:
        data = self.profit_loss_builder.build(db, filters)
        return self._wrap("profit-loss", filters, data)

    def build_balance_sheet(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> ReportResult:
        data = self.balance_sheet_builder.build(db, filters)
        return self._wrap("balance-sheet", filters, data)

    def build_cash_flow(
        self,
        db: Session,
        filters: UniversalReportFilter,
    ) -> ReportResult:
        data = self.cash_flow_builder.build(db, filters)
        return self._wrap("cash-flow", filters, data)

    def export_pdf(
        self,
        db: Session,
        report_name: str,
        filters: UniversalReportFilter,
    ) -> bytes:
        result = self._build_by_name(db, report_name, filters)
        sections = self._to_export_sections(report_name, result.data)
        resolved = self.query_repository.resolve_filters(db, filters)
        return self.pdf_exporter.export_to_bytes(
            company_name=self.company_name,
            report_title=REPORT_NAMES[report_name],
            period=self._period_label(report_name, resolved, result.data),
            sections=sections,
        )

    def export_excel(
        self,
        db: Session,
        report_name: str,
        filters: UniversalReportFilter,
    ) -> bytes:
        result = self._build_by_name(db, report_name, filters)
        sections = self._to_export_sections(report_name, result.data)
        resolved = self.query_repository.resolve_filters(db, filters)
        return self.excel_exporter.export_to_bytes(
            company_name=self.company_name,
            report_title=REPORT_NAMES[report_name],
            period=self._period_label(report_name, resolved, result.data),
            sections=sections,
        )

    def export_csv(
        self,
        db: Session,
        report_name: str,
        filters: UniversalReportFilter,
    ) -> bytes:
        sections = self._to_export_sections(
            report_name,
            self._build_by_name(db, report_name, filters).data,
        )
        if not sections:
            return b""

        section = sections[0]
        return self.csv_exporter.export(
            title=REPORT_NAMES[report_name],
            headers=section.get("headers", []),
            rows=section.get("rows", []),
        )

    def stream_csv(
        self,
        db: Session,
        report_name: str,
        filters: UniversalReportFilter,
    ) -> Generator[bytes, None, None]:
        if report_name == "ledger":
            resolved = self.query_repository.resolve_filters(db, filters)
            account_ids = []
            if resolved.account_id:
                account_ids.append(resolved.account_id)
            account_ids.extend(resolved.parsed_account_ids())
            rows = self.query_repository.stream_ledger_rows(db, resolved, account_ids)
            headers = [
                "Date",
                "Account",
                "Account Name",
                "Debit",
                "Credit",
                "Running Balance",
            ]
            return self.csv_exporter.stream(headers=headers, rows=rows)

        sections = self._to_export_sections(
            report_name,
            self._build_by_name(db, report_name, filters).data,
        )
        if not sections:
            yield b""
            return

        section = sections[0]
        return self.csv_exporter.stream(
            headers=section.get("headers", []),
            rows=section.get("rows", []),
        )

    def _build_by_name(
        self,
        db: Session,
        report_name: str,
        filters: UniversalReportFilter,
    ) -> ReportResult:
        builders = {
            "journal": self.build_journal,
            "ledger": self.build_ledger,
            "trial-balance": self.build_trial_balance,
            "profit-loss": self.build_profit_loss,
            "balance-sheet": self.build_balance_sheet,
            "cash-flow": self.build_cash_flow,
        }
        builder = builders.get(report_name)
        if not builder:
            raise ValueError(f"Unknown report: {report_name}")
        return builder(db, filters)

    def _wrap(
        self,
        report_name: str,
        filters: UniversalReportFilter,
        data: Any,
    ) -> ReportResult:
        return ReportResult(
            meta=ReportMeta(
                report_name=REPORT_NAMES[report_name],
                report_type=report_name,
                period=format_report_period(
                    filters.start_date,
                    filters.end_date,
                    filters.as_of_date,
                ),
                generated_at=datetime.now().isoformat(),
                filters=filters.model_dump(exclude_none=True),
            ),
            data=data,
        )

    def _period_label(
        self,
        report_name: str,
        filters: UniversalReportFilter,
        data: Any,
    ) -> str:
        if report_name == "balance-sheet" and hasattr(data, "as_of_date"):
            return format_report_period(None, None, data.as_of_date)
        if hasattr(data, "period"):
            return data.period
        return format_report_period(filters.start_date, filters.end_date)

    def _to_export_sections(
        self,
        report_name: str,
        data: Any,
    ) -> list[dict[str, Any]]:
        if report_name == "journal":
            return self._journal_sections(data)
        if report_name == "ledger":
            return self._ledger_sections(data)
        if report_name == "trial-balance":
            return self._trial_balance_sections(data)
        if report_name == "profit-loss":
            return self._profit_loss_sections(data)
        if report_name == "balance-sheet":
            return self._balance_sheet_sections(data)
        if report_name == "cash-flow":
            return self._cash_flow_sections(data)
        return []

    def _journal_sections(self, data) -> list[dict[str, Any]]:
        rows = []
        for item in data.transactions.items:
            if isinstance(item, dict):
                narration = item.get("narration", "")
                rows.append(
                    {
                        "Journal #": item["journal_number"],
                        "Date": item["journal_date"],
                        "Reference": item.get("reference_number") or "",
                        "Narration": narration[:80],
                        "Status": item["status"],
                        "Debit": item["total_debit"],
                        "Credit": item["total_credit"],
                    }
                )
            else:
                rows.append(
                    {
                        "Journal #": item.journal_number,
                        "Date": item.journal_date,
                        "Reference": item.reference_number or "",
                        "Narration": item.narration[:80],
                        "Status": item.status.value,
                        "Debit": item.total_debit,
                        "Credit": item.total_credit,
                    }
                )
        return [
            {
                "sheet_name": "Journal",
                "heading": "Journal Entries",
                "headers": [
                    "Journal #",
                    "Date",
                    "Reference",
                    "Narration",
                    "Status",
                    "Debit",
                    "Credit",
                ],
                "rows": rows,
                "totals": {
                    "Debit": data.closing_balance.total_debit,
                    "Credit": data.closing_balance.total_credit,
                },
            }
        ]

    def _ledger_sections(self, data) -> list[dict[str, Any]]:
        rows = []
        for item in data.transactions.items:
            if isinstance(item, dict):
                rows.append(
                    {
                        "Date": item["posting_date"],
                        "Account": item.get("account_code", ""),
                        "Account Name": item.get("account_name", ""),
                        "Debit": item["debit"],
                        "Credit": item["credit"],
                        "Running Balance": item["running_balance"],
                    }
                )
            else:
                account = getattr(item, "account", None)
                rows.append(
                    {
                        "Date": item.posting_date,
                        "Account": account.account_code if account else "",
                        "Account Name": account.account_name if account else "",
                        "Debit": item.debit,
                        "Credit": item.credit,
                        "Running Balance": item.running_balance,
                    }
                )
        return [
            {
                "sheet_name": "Ledger",
                "heading": "General Ledger",
                "headers": [
                    "Date",
                    "Account",
                    "Account Name",
                    "Debit",
                    "Credit",
                    "Running Balance",
                ],
                "rows": rows,
                "totals": {
                    "Debit": data.closing_balance.total_debit,
                    "Credit": data.closing_balance.total_credit,
                },
            }
        ]

    def _trial_balance_sections(self, data) -> list[dict[str, Any]]:
        rows = [
            {
                "Account Code": item["account_code"],
                "Account Name": item["account_name"],
                "Debit": item["total_debit"],
                "Credit": item["total_credit"],
            }
            for item in data.items
        ]
        return [
            {
                "sheet_name": "Trial Balance",
                "headers": ["Account Code", "Account Name", "Debit", "Credit"],
                "rows": rows,
                "totals": {
                    "Debit": data.total_debit,
                    "Credit": data.total_credit,
                },
            }
        ]

    def _profit_loss_sections(self, data) -> list[dict[str, Any]]:
        return [
            {
                "sheet_name": "Revenue",
                "heading": "Revenue",
                "headers": ["Account Code", "Account Name", "Amount"],
                "rows": [
                    {
                        "Account Code": r["account_code"],
                        "Account Name": r["account_name"],
                        "Amount": r["amount"],
                    }
                    for r in data.revenue
                ],
                "totals": {"Amount": data.total_revenue},
            },
            {
                "sheet_name": "COGS",
                "heading": "Cost of Goods Sold",
                "headers": ["Account Code", "Account Name", "Amount"],
                "rows": [
                    {
                        "Account Code": r["account_code"],
                        "Account Name": r["account_name"],
                        "Amount": r["amount"],
                    }
                    for r in data.cogs
                ],
                "totals": {"Amount": data.total_cogs},
            },
            {
                "sheet_name": "Operating Expenses",
                "heading": "Operating Expenses",
                "headers": ["Account Code", "Account Name", "Amount"],
                "rows": [
                    {
                        "Account Code": r["account_code"],
                        "Account Name": r["account_name"],
                        "Amount": r["amount"],
                    }
                    for r in data.operating_expenses
                ],
                "totals": {"Amount": data.total_operating_expenses},
            },
            {
                "sheet_name": "Summary",
                "heading": "Profit & Loss Summary",
                "headers": ["Metric", "Amount"],
                "rows": [
                    {"Metric": "Total Revenue", "Amount": data.total_revenue},
                    {"Metric": "Total COGS", "Amount": data.total_cogs},
                    {"Metric": "Gross Profit", "Amount": data.gross_profit},
                    {
                        "Metric": "Operating Expenses",
                        "Amount": data.total_operating_expenses,
                    },
                    {"Metric": "Net Profit", "Amount": data.net_profit},
                ],
            },
        ]

    def _balance_sheet_sections(self, data) -> list[dict[str, Any]]:
        return [
            {
                "sheet_name": "Assets",
                "heading": "Assets",
                "headers": ["Account Code", "Account Name", "Amount"],
                "rows": [
                    {
                        "Account Code": r["account_code"],
                        "Account Name": r["account_name"],
                        "Amount": r["amount"],
                    }
                    for r in data.assets
                ],
                "totals": {"Amount": data.total_assets},
            },
            {
                "sheet_name": "Liabilities",
                "heading": "Liabilities",
                "headers": ["Account Code", "Account Name", "Amount"],
                "rows": [
                    {
                        "Account Code": r["account_code"],
                        "Account Name": r["account_name"],
                        "Amount": r["amount"],
                    }
                    for r in data.liabilities
                ],
                "totals": {"Amount": data.total_liabilities},
            },
            {
                "sheet_name": "Equity",
                "heading": "Equity",
                "headers": ["Account Code", "Account Name", "Amount"],
                "rows": [
                    {
                        "Account Code": r["account_code"],
                        "Account Name": r["account_name"],
                        "Amount": r["amount"],
                    }
                    for r in data.equity
                ],
                "totals": {"Amount": data.total_equity},
            },
        ]

    def _cash_flow_sections(self, data) -> list[dict[str, Any]]:
        sections = []
        for key, label in [
            ("operating", "Operating Activities"),
            ("investing", "Investing Activities"),
            ("financing", "Financing Activities"),
        ]:
            activity = getattr(data, key)
            sections.append(
                {
                    "sheet_name": label[:31],
                    "heading": label,
                    "headers": ["Account Code", "Account Name", "Amount"],
                    "rows": [
                        {
                            "Account Code": item["account_code"],
                            "Account Name": item["account_name"],
                            "Amount": item["amount"],
                        }
                        for item in activity["items"]
                    ],
                    "totals": {"Amount": activity["total"]},
                }
            )
        sections.append(
            {
                "sheet_name": "Summary",
                "heading": "Cash Flow Summary",
                "headers": ["Metric", "Amount"],
                "rows": [
                    {"Metric": "Opening Cash", "Amount": data.opening_cash},
                    {"Metric": "Net Cash Flow", "Amount": data.net_cash_flow},
                    {"Metric": "Closing Cash", "Amount": data.closing_cash},
                ],
            }
        )
        return sections
