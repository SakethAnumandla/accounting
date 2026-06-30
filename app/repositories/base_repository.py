import math
from typing import Any, Generic, TypeVar

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from app.db.base import Base
from app.performance.pagination import clamp_page_size
from app.utils.pagination import PaginatedResult

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Generic repository providing reusable CRUD and query operations."""

    def __init__(self, model: type[ModelType]) -> None:
        self.model = model

    def _base_query(
        self,
        db: Session,
        eager_load: list[Any] | None = None,
    ):
        query = db.query(self.model)
        if eager_load:
            for option in eager_load:
                query = query.options(option)
        return self._apply_soft_delete_filter(query)

    def _apply_soft_delete_filter(self, query):
        if hasattr(self.model, "is_deleted"):
            return query.filter(self.model.is_deleted.is_(False))
        return query

    def create(
        self,
        db: Session,
        obj: ModelType,
        *,
        refresh: bool = True,
    ) -> ModelType:
        db.add(obj)
        db.flush()
        if refresh:
            db.refresh(obj)
        return obj

    def bulk_create(
        self,
        db: Session,
        objects: list[ModelType],
        *,
        refresh: bool = False,
    ) -> list[ModelType]:
        db.add_all(objects)
        db.flush()
        if refresh:
            for obj in objects:
                db.refresh(obj)
        return objects

    def get(
        self,
        db: Session,
        *,
        eager_load: list[Any] | None = None,
        **filters: Any,
    ) -> ModelType | None:
        query = self._base_query(db, eager_load)
        for key, value in filters.items():
            query = query.filter(getattr(self.model, key) == value)
        return query.first()

    def get_by_id(
        self,
        db: Session,
        record_id: int,
        *,
        eager_load: list[Any] | None = None,
    ) -> ModelType | None:
        return (
            self._base_query(db, eager_load)
            .filter(self.model.id == record_id)
            .first()
        )

    def get_all(
        self,
        db: Session,
        *,
        order_by: Any | None = None,
        eager_load: list[Any] | None = None,
        **filters: Any,
    ) -> list[ModelType]:
        query = self._base_query(db, eager_load)
        for key, value in filters.items():
            if value is not None:
                query = query.filter(getattr(self.model, key) == value)
        if order_by is not None:
            if isinstance(order_by, tuple):
                query = query.order_by(*order_by)
            else:
                query = query.order_by(order_by)
        return query.all()

    def update(
        self,
        db: Session,
        obj: ModelType,
        *,
        refresh: bool = True,
    ) -> ModelType:
        db.flush()
        if refresh:
            db.refresh(obj)
        return obj

    def bulk_update(
        self,
        db: Session,
        objects: list[ModelType],
        *,
        refresh: bool = False,
    ) -> list[ModelType]:
        db.flush()
        if refresh:
            for obj in objects:
                db.refresh(obj)
        return objects

    def delete(self, db: Session, obj: ModelType) -> None:
        if hasattr(obj, "is_deleted") and hasattr(obj, "deleted_at"):
            obj.is_deleted = True
            from datetime import datetime, timezone

            obj.deleted_at = datetime.now(timezone.utc)
            db.flush()
            return
        db.delete(obj)

    def bulk_delete(self, db: Session, objects: list[ModelType]) -> None:
        for obj in objects:
            self.delete(db, obj)
        db.flush()

    def exists(self, db: Session, **filters: Any) -> bool:
        return self.count(db, **filters) > 0

    def count(self, db: Session, **filters: Any) -> int:
        query = db.query(func.count(self.model.id))
        for key, value in filters.items():
            if value is not None:
                query = query.filter(getattr(self.model, key) == value)
        if hasattr(self.model, "is_deleted"):
            query = query.filter(self.model.is_deleted.is_(False))
        return query.scalar() or 0

    def paginate(
        self,
        db: Session,
        *,
        page: int = 1,
        page_size: int = 20,
        order_by: Any | None = None,
        eager_load: list[Any] | None = None,
        **filters: Any,
    ) -> PaginatedResult[Any]:
        page_size = clamp_page_size(page_size)
        query = self._base_query(db, eager_load)
        for key, value in filters.items():
            if value is not None:
                query = query.filter(getattr(self.model, key) == value)
        if order_by is not None:
            if isinstance(order_by, tuple):
                query = query.order_by(*order_by)
            else:
                query = query.order_by(order_by)

        total = query.count()
        items = (
            query.offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        total_pages = math.ceil(total / page_size) if total else 0

        return PaginatedResult(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )


def selectinload_relationship(relationship: Any) -> Any:
    return selectinload(relationship)


def joinedload_relationship(relationship: Any) -> Any:
    return joinedload(relationship)
