from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.reports.formatter import format_currency, format_report_period


class PdfExporter:

    def export_to_bytes(
        self,
        *,
        company_name: str,
        report_title: str,
        period: str,
        sections: list[dict[str, Any]],
        logo_path: str | None = None,
    ) -> bytes:
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            leftMargin=0.5 * inch,
            rightMargin=0.5 * inch,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch,
        )

        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Heading1"],
            fontSize=16,
            spaceAfter=6,
        )
        subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            textColor=colors.grey,
        )

        story = [
            Paragraph(company_name, title_style),
            Paragraph(report_title, styles["Heading2"]),
            Paragraph(period, subtitle_style),
            Paragraph(f"Generated: {generated_at}", subtitle_style),
            Spacer(1, 12),
        ]

        for index, section in enumerate(sections):
            if index > 0:
                story.append(PageBreak())

            heading = section.get("heading")
            if heading:
                story.append(Paragraph(heading, styles["Heading3"]))
                story.append(Spacer(1, 6))

            table_data = self._build_table(section)
            if table_data:
                table = Table(table_data, repeatRows=1)
                table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
                            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                            ("FONTSIZE", (0, 0), (-1, -1), 8),
                            ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F2F2")]),
                            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                        ]
                    )
                )
                story.append(table)

            totals = section.get("totals")
            if totals:
                story.append(Spacer(1, 8))
                for label, value in totals.items():
                    story.append(
                        Paragraph(
                            f"<b>{label}:</b> {format_currency(value)}",
                            styles["Normal"],
                        )
                    )

        doc.build(
            story,
            onFirstPage=lambda c, d: self._footer(c, d, generated_at),
            onLaterPages=lambda c, d: self._footer(c, d, generated_at),
        )
        return buffer.getvalue()

    def export_to_file(self, path: Path, **kwargs) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.export_to_bytes(**kwargs))
        return str(path)

    def _build_table(self, section: dict[str, Any]) -> list[list[str]]:
        headers = section.get("headers", [])
        rows = section.get("rows", [])
        if not headers:
            return []

        data = [headers]
        for row in rows:
            data.append([str(row.get(h, "")) for h in headers])
        return data

    def _footer(self, canvas, doc, generated_at: str) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(
            0.5 * inch,
            0.4 * inch,
            f"Accounting Engine | Generated {generated_at}",
        )
        canvas.drawRightString(
            doc.pagesize[0] - 0.5 * inch,
            0.4 * inch,
            f"Page {canvas.getPageNumber()}",
        )
        canvas.restoreState()
