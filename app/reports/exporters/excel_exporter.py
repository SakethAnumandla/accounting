from datetime import datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.reports.formatter import format_currency, format_date, format_report_period


class ExcelExporter:
    HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
    HEADER_FONT = Font(color="FFFFFF", bold=True)
    TOTAL_FILL = PatternFill("solid", fgColor="D9E2F3")
    THIN_BORDER = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    def export_to_bytes(
        self,
        *,
        company_name: str,
        report_title: str,
        period: str,
        sections: list[dict[str, Any]],
    ) -> bytes:
        workbook = Workbook()
        workbook.remove(workbook.active)

        for index, section in enumerate(sections):
            title = section.get("sheet_name", f"Sheet{index + 1}")
            worksheet = workbook.create_sheet(title=title[:31])
            self._write_section(
                worksheet,
                company_name=company_name,
                report_title=report_title,
                period=period,
                section=section,
            )

        if not workbook.sheetnames:
            worksheet = workbook.create_sheet("Report")
            worksheet["A1"] = report_title

        buffer = BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    def export_to_file(
        self,
        path: Path,
        **kwargs,
    ) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.export_to_bytes(**kwargs))
        return str(path)

    def _write_section(
        self,
        worksheet,
        *,
        company_name: str,
        report_title: str,
        period: str,
        section: dict[str, Any],
    ) -> None:
        worksheet["A1"] = company_name
        worksheet["A1"].font = Font(size=14, bold=True)
        worksheet["A2"] = report_title
        worksheet["A2"].font = Font(size=12, bold=True)
        worksheet["A3"] = period
        worksheet["A4"] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        headers = section.get("headers", [])
        rows = section.get("rows", [])
        start_row = 6

        for col_idx, header in enumerate(headers, start=1):
            cell = worksheet.cell(row=start_row, column=col_idx, value=header)
            cell.fill = self.HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.border = self.THIN_BORDER
            cell.alignment = Alignment(horizontal="center")

        for row_idx, row in enumerate(rows, start=start_row + 1):
            for col_idx, header in enumerate(headers, start=1):
                value = row.get(header)
                cell = worksheet.cell(row=row_idx, column=col_idx, value=value)
                cell.border = self.THIN_BORDER
                if isinstance(value, (Decimal, int, float)) and header.lower() in {
                    "debit",
                    "credit",
                    "amount",
                    "balance",
                    "total",
                    "running balance",
                }:
                    cell.number_format = "#,##0.00"
                    cell.alignment = Alignment(horizontal="right")

        totals = section.get("totals")
        if totals:
            total_row = start_row + len(rows) + 1
            worksheet.cell(row=total_row, column=1, value="Totals").font = Font(
                bold=True
            )
            for col_idx, header in enumerate(headers, start=1):
                if header in totals:
                    cell = worksheet.cell(
                        row=total_row,
                        column=col_idx,
                        value=totals[header],
                    )
                    cell.font = Font(bold=True)
                    cell.fill = self.TOTAL_FILL
                    cell.number_format = "#,##0.00"

        worksheet.freeze_panes = worksheet.cell(row=start_row + 1, column=1)
        self._auto_width(worksheet)

    def write_rows(
        self,
        worksheet,
        *,
        headers: list[str],
        rows,
        start_row: int = 6,
    ) -> int:
        """Write rows iteratively to avoid loading the full dataset in memory."""
        for col_idx, header in enumerate(headers, start=1):
            cell = worksheet.cell(row=start_row, column=col_idx, value=header)
            cell.fill = self.HEADER_FILL
            cell.font = self.HEADER_FONT
            cell.border = self.THIN_BORDER
            cell.alignment = Alignment(horizontal="center")

        row_idx = start_row + 1
        for row in rows:
            for col_idx, header in enumerate(headers, start=1):
                value = row.get(header)
                cell = worksheet.cell(row=row_idx, column=col_idx, value=value)
                cell.border = self.THIN_BORDER
                if isinstance(value, (Decimal, int, float)) and header.lower() in {
                    "debit",
                    "credit",
                    "amount",
                    "balance",
                    "total",
                    "running balance",
                }:
                    cell.number_format = "#,##0.00"
                    cell.alignment = Alignment(horizontal="right")
            row_idx += 1
        return row_idx

    def _auto_width(self, worksheet) -> None:
        for column_cells in worksheet.columns:
            length = 0
            column = get_column_letter(column_cells[0].column)
            for cell in column_cells:
                if cell.value is not None:
                    length = max(length, len(str(cell.value)))
            worksheet.column_dimensions[column].width = min(length + 2, 50)
