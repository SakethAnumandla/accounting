import shutil
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.audit.audit_manager import AuditManager
from app.audit.events import attachment_deleted, attachment_uploaded
from app.audit.serializers import attachment_snapshot
from app.exceptions import AttachmentNotFoundException, InvalidFileException
from app.exceptions.journal import JournalNotFoundException
from app.models.file_attachment import FileAttachment
from app.repositories.file_attachment_repository import FileAttachmentRepository
from app.repositories.journal_repository import JournalRepository
from app.schemas.service_result import ServiceResult
from app.services.base import BaseService

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".xlsx", ".xls", ".csv"}
MAX_FILE_SIZE = 10 * 1024 * 1024


class FileAttachmentService(BaseService):

    STORAGE_PATH = Path("app/storage/attachments")

    def __init__(
        self,
        repository: FileAttachmentRepository,
        journal_repository: JournalRepository,
        audit_manager: AuditManager,
    ) -> None:
        super().__init__(audit_manager)
        self.repository = repository
        self.journal_repository = journal_repository
        self.STORAGE_PATH.mkdir(parents=True, exist_ok=True)

    def upload(
        self,
        db: Session,
        journal_id: int,
        file: UploadFile,
    ) -> ServiceResult[FileAttachment]:
        def validate() -> None:
            if not self.journal_repository.get_by_id(db, journal_id, load_lines=False):
                raise JournalNotFoundException(journal_id)
            if not file.filename:
                raise InvalidFileException("File name is required.")
            extension = Path(file.filename).suffix.lower()
            if extension not in ALLOWED_EXTENSIONS:
                raise InvalidFileException(
                    f"File type '{extension}' is not allowed."
                )

        def process() -> FileAttachment:
            file_path = self.STORAGE_PATH / file.filename
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file_size = file_path.stat().st_size
            if file_size > MAX_FILE_SIZE:
                file_path.unlink(missing_ok=True)
                raise InvalidFileException("File exceeds maximum allowed size.")

            attachment = FileAttachment(
                journal_id=journal_id,
                file_name=file.filename,
                original_name=file.filename,
                file_path=str(file_path),
                file_size=file_size,
                mime_type=file.content_type or "application/octet-stream",
            )
            return self.repository.create(db, attachment)

        return self._run_write(
            db,
            operation="upload_attachment",
            validate=validate,
            process=process,
            audit=attachment_uploaded,
            message="Attachment uploaded successfully.",
        )

    def get_all(self, db: Session) -> list[FileAttachment]:
        return self._run_read(
            "list_attachments",
            lambda: self.repository.get_all(db),
        )

    def query(self, db: Session, filters):
        return self._run_read(
            "query_attachments",
            lambda: self.repository.query(db, filters),
        )

    def get_by_id(self, db: Session, attachment_id: int) -> FileAttachment:
        return self._run_read(
            "get_attachment",
            lambda: self._get_attachment_or_raise(db, attachment_id),
        )

    def delete(
        self,
        db: Session,
        attachment_id: int,
    ) -> ServiceResult[dict]:
        attachment = self._get_attachment_or_raise(db, attachment_id)
        before = attachment_snapshot(attachment)

        def process() -> dict:
            path = Path(attachment.file_path)
            if path.exists():
                path.unlink()
            self.repository.delete(db, attachment)
            return {"id": attachment_id}

        return self._run_write(
            db,
            operation="delete_attachment",
            validate=lambda: None,
            process=process,
            audit=attachment_deleted(attachment_id, before),
            message="Attachment deleted successfully.",
        )

    def _get_attachment_or_raise(
        self,
        db: Session,
        attachment_id: int,
    ) -> FileAttachment:
        attachment = self.repository.get_by_id(db, attachment_id)
        if not attachment:
            raise AttachmentNotFoundException(attachment_id)
        return attachment
