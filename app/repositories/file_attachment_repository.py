import math
from datetime import datetime

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.file_attachment import FileAttachment
from app.repositories.base_repository import BaseRepository
from app.schemas.filters import AttachmentListFilter
from app.utils.pagination import PaginatedResult
from app.utils.sorting import resolve_order_by


class FileAttachmentRepository(BaseRepository[FileAttachment]):

    SORTABLE_FIELDS = {
        "created_at": FileAttachment.created_at,
        "file_name": FileAttachment.file_name,
        "file_size": FileAttachment.file_size,
        "mime_type": FileAttachment.mime_type,
        "original_name": FileAttachment.original_name,
    }

    def __init__(self) -> None:
        super().__init__(FileAttachment)

    def get_all(self, db: Session) -> list[FileAttachment]:
        return super().get_all(
            db,
            order_by=FileAttachment.created_at.desc(),
        )

    def query(
        self,
        db: Session,
        filters: AttachmentListFilter,
    ) -> PaginatedResult[FileAttachment]:
        query = self._base_query(db)

        if filters.journal_id is not None:
            query = query.filter(FileAttachment.journal_id == filters.journal_id)
        if filters.mime_type:
            query = query.filter(FileAttachment.mime_type.ilike(filters.mime_type))
        if filters.extension:
            ext = filters.extension if filters.extension.startswith(".") else f".{filters.extension}"
            query = query.filter(FileAttachment.file_name.ilike(f"%{ext}"))
        if filters.start_date is not None:
            query = query.filter(
                FileAttachment.created_at
                >= datetime.combine(filters.start_date, datetime.min.time())
            )
        if filters.end_date is not None:
            query = query.filter(
                FileAttachment.created_at
                <= datetime.combine(filters.end_date, datetime.max.time())
            )
        if filters.min_size is not None:
            query = query.filter(FileAttachment.file_size >= filters.min_size)
        if filters.max_size is not None:
            query = query.filter(FileAttachment.file_size <= filters.max_size)
        if filters.filename:
            query = query.filter(
                FileAttachment.original_name.ilike(f"%{filters.filename}%")
            )
        if filters.search:
            term = f"%{filters.search}%"
            query = query.filter(
                or_(
                    FileAttachment.original_name.ilike(term),
                    FileAttachment.file_name.ilike(term),
                    FileAttachment.mime_type.ilike(term),
                )
            )

        order_by = resolve_order_by(
            FileAttachment,
            filters.sort,
            filters.order,
            default=FileAttachment.created_at,
            allowed_fields=self.SORTABLE_FIELDS,
        )
        query = query.order_by(order_by)

        total = query.count()
        items = (
            query.offset(filters.offset)
            .limit(filters.page_size)
            .all()
        )
        return PaginatedResult(
            items=items,
            total=total,
            page=filters.page,
            page_size=filters.page_size,
            total_pages=math.ceil(total / filters.page_size) if total else 0,
        )
