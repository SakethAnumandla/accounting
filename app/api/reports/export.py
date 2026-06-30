from fastapi import APIRouter, Depends
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.api.reports.filters import report_filter_params
from app.api.openapi import STANDARD_RESPONSES
from app.db.dependencies import get_db
from app.reports.filters import UniversalReportFilter
from app.repositories.dependencies import get_export_service
from app.services.reports.export_service import ExportService

router = APIRouter(
    prefix="/reports/export",
    tags=["Reports"],
)


@router.get(
    "/pdf/{report_name}",
    summary="Export report as PDF",
    description="Generates and downloads a report in PDF format.",
    responses={200: {"description": "PDF file."}, **STANDARD_RESPONSES},
)
def export_pdf(
    report_name: str,
    db: Session = Depends(get_db),
    service: ExportService = Depends(get_export_service),
    filters: UniversalReportFilter = Depends(report_filter_params),
):
    content = service.export_pdf(db, report_name, filters)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{report_name}.pdf"'
        },
    )


@router.get(
    "/excel/{report_name}",
    summary="Export report as Excel",
    description="Generates and downloads a report in Excel format.",
    responses={200: {"description": "Excel file."}, **STANDARD_RESPONSES},
)
def export_excel(
    report_name: str,
    db: Session = Depends(get_db),
    service: ExportService = Depends(get_export_service),
    filters: UniversalReportFilter = Depends(report_filter_params),
):
    content = service.export_excel(db, report_name, filters)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{report_name}.xlsx"'
        },
    )


@router.get(
    "/csv/{report_name}",
    summary="Export report as CSV",
    description="Generates and downloads a report in CSV format. Supports streaming.",
    responses={200: {"description": "CSV file."}, **STANDARD_RESPONSES},
)
def export_csv(
    report_name: str,
    db: Session = Depends(get_db),
    service: ExportService = Depends(get_export_service),
    filters: UniversalReportFilter = Depends(report_filter_params),
):
    if filters.stream:
        stream = service.stream_csv(db, report_name, filters)
        return StreamingResponse(
            stream,
            media_type="text/csv",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{report_name}.csv"'
                )
            },
        )

    content = service.export_csv(db, report_name, filters)
    return Response(
        content=content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{report_name}.csv"'
        },
    )
