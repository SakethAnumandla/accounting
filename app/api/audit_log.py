from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.helpers import to_paginated, to_success
from app.api.openapi import STANDARD_RESPONSES, paginated_example
from app.db.dependencies import get_db
from app.repositories.dependencies import get_audit_log_service
from app.schemas.audit_log import (
    AuditLogFilter,
    audit_log_filter_params,
    audit_log_query_params,
)
from app.services.audit_log_service import AuditLogService

router = APIRouter(
    prefix="/audit-logs",
    tags=["Audit Logs"],
)


@router.get(
    "/",
    summary="List audit logs",
    description="Returns a paginated, filterable, and searchable audit log listing.",
    responses={
        200: {
            "description": "Audit logs retrieved.",
            "content": {
                "application/json": {
                    "example": paginated_example([], total_records=0)
                }
            },
        },
        **STANDARD_RESPONSES,
    },
)
def get_audit_logs(
    db: Session = Depends(get_db),
    service: AuditLogService = Depends(get_audit_log_service),
    filters: AuditLogFilter = Depends(audit_log_filter_params),
):
    result = service.query(db, filters)
    return to_paginated(
        result,
        "Audit logs retrieved successfully.",
        lambda item: item,
    )


@router.get(
    "/export/pdf",
    summary="Export audit logs to PDF",
    description="Downloads audit logs as a PDF file for the selected filters.",
    responses={200: {"description": "PDF export."}, **STANDARD_RESPONSES},
)
def export_audit_logs_pdf(
    db: Session = Depends(get_db),
    service: AuditLogService = Depends(get_audit_log_service),
    filters: AuditLogFilter = Depends(audit_log_filter_params),
):
    content = service.export_pdf(db, filters)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="audit-logs.pdf"'},
    )


@router.get(
    "/export/excel",
    summary="Export audit logs to Excel",
    description="Downloads audit logs as an Excel file for the selected filters.",
    responses={200: {"description": "Excel export."}, **STANDARD_RESPONSES},
)
def export_audit_logs_excel(
    db: Session = Depends(get_db),
    service: AuditLogService = Depends(get_audit_log_service),
    filters: AuditLogFilter = Depends(audit_log_filter_params),
):
    content = service.export_excel(db, filters)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="audit-logs.xlsx"'},
    )


@router.get(
    "/export/csv",
    summary="Export audit logs to CSV",
    description="Downloads audit logs as a CSV file for the selected filters.",
    responses={200: {"description": "CSV export."}, **STANDARD_RESPONSES},
)
def export_audit_logs_csv(
    db: Session = Depends(get_db),
    service: AuditLogService = Depends(get_audit_log_service),
    filters: AuditLogFilter = Depends(audit_log_filter_params),
):
    content = service.export_csv(db, filters)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="audit-logs.csv"'},
    )


@router.get(
    "/module/{module}",
    summary="Audit logs by module",
    description="Returns paginated audit logs filtered by module name.",
    responses={200: {"description": "Audit logs retrieved."}, **STANDARD_RESPONSES},
)
def get_audit_logs_by_module(
    module: str,
    db: Session = Depends(get_db),
    service: AuditLogService = Depends(get_audit_log_service),
    filters: AuditLogFilter = Depends(audit_log_query_params),
):
    scoped = filters.model_copy(update={"module": module})
    result = service.get_by_module(db, module, scoped)
    return to_paginated(
        result,
        f"Audit logs for module '{module}' retrieved successfully.",
        lambda item: item,
    )


@router.get(
    "/entity/{entity}",
    summary="Audit logs by entity",
    description="Returns paginated audit logs filtered by entity name.",
    responses={200: {"description": "Audit logs retrieved."}, **STANDARD_RESPONSES},
)
def get_audit_logs_by_entity(
    entity: str,
    db: Session = Depends(get_db),
    service: AuditLogService = Depends(get_audit_log_service),
    filters: AuditLogFilter = Depends(audit_log_query_params),
):
    scoped = filters.model_copy(update={"entity": entity})
    result = service.get_by_entity(db, entity, scoped)
    return to_paginated(
        result,
        f"Audit logs for entity '{entity}' retrieved successfully.",
        lambda item: item,
    )


@router.get(
    "/action/{action}",
    summary="Audit logs by action",
    description="Returns paginated audit logs filtered by action name.",
    responses={200: {"description": "Audit logs retrieved."}, **STANDARD_RESPONSES},
)
def get_audit_logs_by_action(
    action: str,
    db: Session = Depends(get_db),
    service: AuditLogService = Depends(get_audit_log_service),
    filters: AuditLogFilter = Depends(audit_log_query_params),
):
    scoped = filters.model_copy(update={"action": action})
    result = service.get_by_action(db, action, scoped)
    return to_paginated(
        result,
        f"Audit logs for action '{action}' retrieved successfully.",
        lambda item: item,
    )


@router.get(
    "/{audit_id}",
    summary="Get audit log",
    description="Returns a single audit log entry by ID.",
    responses={200: {"description": "Audit log retrieved."}, **STANDARD_RESPONSES},
)
def get_audit_log(
    audit_id: int,
    db: Session = Depends(get_db),
    service: AuditLogService = Depends(get_audit_log_service),
):
    log = service.get_by_id(db, audit_id)
    return to_success(log, "Audit log retrieved successfully.")
