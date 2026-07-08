import math

from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload

from app.models.journal import JournalEntry
from app.repositories.base_repository import BaseRepository
from app.schemas.filters import JournalListFilter
from app.utils.pagination import PaginatedResult
from app.utils.sorting import resolve_order_by


class JournalRepository(BaseRepository[JournalEntry]):

    SORTABLE_FIELDS = {
        "journal_date": JournalEntry.journal_date,
        "journal_number": JournalEntry.journal_number,
        "created_at": JournalEntry.created_at,
        "status": JournalEntry.status,
        "entry_type": JournalEntry.entry_type,
        "reference_number": JournalEntry.reference_number,
    }

    def __init__(self) -> None:
        super().__init__(JournalEntry)

    def get_by_id(
        self,
        db: Session,
        journal_id: int,
        *,
        load_lines: bool = True,
    ) -> JournalEntry | None:
        eager_load = None
        if load_lines:
            eager_load = [selectinload(JournalEntry.journal_lines)]
        return super().get_by_id(db, journal_id, eager_load=eager_load)

    def get_by_number(
        self,
        db: Session,
        journal_number: str,
        *,
        load_lines: bool = False,
    ) -> JournalEntry | None:
        eager_load = None
        if load_lines:
            eager_load = [selectinload(JournalEntry.journal_lines)]
        return self.get(
            db,
            journal_number=journal_number,
            eager_load=eager_load,
        )

    def get_all(
        self,
        db: Session,
        *,
        load_lines: bool = True,
    ) -> list[JournalEntry]:
        eager_load = None
        if load_lines:
            eager_load = [selectinload(JournalEntry.journal_lines)]
        return super().get_all(
            db,
            order_by=(
                JournalEntry.journal_date.desc(),
                JournalEntry.id.desc(),
            ),
            eager_load=eager_load,
        )

    def query(
        self,
        db: Session,
        filters: JournalListFilter,
        *,
        load_lines: bool = True,
    ) -> PaginatedResult[JournalEntry]:
        eager_load = [selectinload(JournalEntry.journal_lines)] if load_lines else None
        query = self._base_query(db, eager_load)

        if filters.status is not None:
            query = query.filter(JournalEntry.status == filters.status)
        if filters.entry_type is not None:
            query = query.filter(JournalEntry.entry_type == filters.entry_type)
        if filters.journal_date is not None:
            query = query.filter(JournalEntry.journal_date == filters.journal_date)
        if filters.start_date is not None:
            query = query.filter(JournalEntry.journal_date >= filters.start_date)
        if filters.end_date is not None:
            query = query.filter(JournalEntry.journal_date <= filters.end_date)
        if filters.reference_number:
            query = query.filter(
                JournalEntry.reference_number.ilike(f"%{filters.reference_number}%")
            )
        if filters.source_type:
            query = query.filter(JournalEntry.source_type == filters.source_type)
        if filters.source_id:
            query = query.filter(JournalEntry.source_id == filters.source_id)
        if filters.journal_number:
            query = query.filter(
                JournalEntry.journal_number.ilike(f"%{filters.journal_number}%")
            )
        if filters.search:
            term = f"%{filters.search}%"
            query = query.filter(
                or_(
                    JournalEntry.journal_number.ilike(term),
                    JournalEntry.reference_number.ilike(term),
                    JournalEntry.source_id.ilike(term),
                    JournalEntry.narration.ilike(term),
                )
            )

        order_by = resolve_order_by(
            JournalEntry,
            filters.sort,
            filters.order,
            default=JournalEntry.journal_date,
            allowed_fields=self.SORTABLE_FIELDS,
        )
        if filters.sort != "journal_number":
            query = query.order_by(order_by, JournalEntry.id.desc())
        else:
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

    def get_by_id_for_update(
        self,
        db: Session,
        journal_id: int,
        *,
        load_lines: bool = True,
    ) -> JournalEntry | None:
        from sqlalchemy.orm import selectinload

        query = (
            db.query(JournalEntry)
            .filter(JournalEntry.id == journal_id)
            .with_for_update()
        )
        if load_lines:
            query = query.options(selectinload(JournalEntry.journal_lines))
        return query.first()

    def get_last_journal(self, db: Session) -> JournalEntry | None:
        return (
            self._base_query(db)
            .order_by(JournalEntry.id.desc())
            .first()
        )

    def get_last_reversal(self, db: Session) -> JournalEntry | None:
        return (
            self._base_query(db)
            .filter(JournalEntry.journal_number.like("RV%"))
            .order_by(JournalEntry.id.desc())
            .first()
        )
