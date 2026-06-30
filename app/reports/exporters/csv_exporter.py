import csv
import io
from datetime import datetime
from typing import Any, Generator, Iterable

from app.reports.formatter import format_currency, format_date


class CsvExporter:
    CHUNK_SIZE = 500

    def export(
        self,
        *,
        title: str,
        headers: list[str],
        rows: Iterable[dict[str, Any]],
        fieldnames: list[str] | None = None,
    ) -> bytes:
        buffer = io.StringIO()
        columns = fieldnames or headers
        writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(self._format_row(row, columns))
        return buffer.getvalue().encode("utf-8")

    def stream(
        self,
        *,
        headers: list[str],
        rows: Iterable[dict[str, Any]],
        fieldnames: list[str] | None = None,
    ) -> Generator[bytes, None, None]:
        columns = fieldnames or headers
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        yield buffer.getvalue().encode("utf-8")
        buffer.seek(0)
        buffer.truncate(0)

        count = 0
        for row in rows:
            writer.writerow(self._format_row(row, columns))
            count += 1
            if count >= self.CHUNK_SIZE:
                yield buffer.getvalue().encode("utf-8")
                buffer.seek(0)
                buffer.truncate(0)
                count = 0

        if count:
            yield buffer.getvalue().encode("utf-8")

    def _format_row(self, row: dict[str, Any], columns: list[str]) -> dict[str, Any]:
        formatted = {}
        for col in columns:
            value = row.get(col)
            if hasattr(value, "value"):
                value = value.value
            if isinstance(value, (int, float)) and col in {
                "debit",
                "credit",
                "amount",
                "total_debit",
                "total_credit",
                "balance",
                "running_balance",
            }:
                formatted[col] = format_currency(value)
            elif hasattr(value, "isoformat"):
                formatted[col] = format_date(value)
            else:
                formatted[col] = value
        return formatted

    @staticmethod
    def timestamp_footer() -> str:
        return f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
