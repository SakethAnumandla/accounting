from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.helpers import to_paginated, to_success
from app.api.openapi import STANDARD_RESPONSES, paginated_example
from app.db.dependencies import get_db
from app.repositories.dependencies import get_file_attachment_service
from app.schemas.file_attachment import FileAttachmentResponse
from app.schemas.filters import AttachmentListFilter, attachment_filter_params
from app.services.file_attachment_service import FileAttachmentService

router = APIRouter(
    prefix="/attachments",
    tags=["File Storage"],
)


@router.post(
    "/{journal_id}",
    status_code=status.HTTP_201_CREATED,
    summary="Upload attachment",
    description="Uploads a file attachment linked to a journal entry.",
    responses={201: {"description": "Attachment uploaded."}, **STANDARD_RESPONSES},
)
def upload_attachment(
    journal_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    service: FileAttachmentService = Depends(get_file_attachment_service),
):
    result = service.upload(db=db, journal_id=journal_id, file=file)
    return to_success(
        FileAttachmentResponse.model_validate(result.data),
        result.message,
    )


@router.get(
    "/",
    summary="List attachments",
    description="Returns a paginated, filterable list of file attachments.",
    responses={
        200: {
            "description": "Attachments retrieved.",
            "content": {
                "application/json": {
                    "example": paginated_example([], total_records=0)
                }
            },
        },
        **STANDARD_RESPONSES,
    },
)
def get_attachments(
    db: Session = Depends(get_db),
    service: FileAttachmentService = Depends(get_file_attachment_service),
    filters: AttachmentListFilter = Depends(attachment_filter_params),
):
    result = service.query(db, filters)
    return to_paginated(
        result,
        "Attachments retrieved successfully.",
        FileAttachmentResponse.model_validate,
    )


@router.get(
    "/{attachment_id}/download",
    summary="Download attachment",
    description="Streams a file attachment to the client.",
    responses={200: {"description": "File download."}, **STANDARD_RESPONSES},
)
def download_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
    service: FileAttachmentService = Depends(get_file_attachment_service),
):
    attachment = service.get_by_id(db, attachment_id)
    return FileResponse(
        path=attachment.file_path,
        filename=attachment.original_name,
        media_type=attachment.mime_type,
    )


@router.delete(
    "/{attachment_id}",
    summary="Delete attachment",
    description="Deletes an attachment and its stored file.",
    responses={200: {"description": "Attachment deleted."}, **STANDARD_RESPONSES},
)
def delete_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
    service: FileAttachmentService = Depends(get_file_attachment_service),
):
    result = service.delete(db, attachment_id)
    return to_success(result.data, result.message)
