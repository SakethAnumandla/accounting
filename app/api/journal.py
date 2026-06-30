from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.helpers import to_paginated, to_success
from app.api.openapi import STANDARD_RESPONSES, paginated_example
from app.db.dependencies import get_db
from app.repositories.dependencies import (
    get_journal_posting_service,
    get_journal_reversal_service,
    get_journal_service,
)
from app.schemas.filters import JournalListFilter, journal_filter_params
from app.schemas.journal import (
    JournalCreate,
    JournalResponse,
    JournalUpdate,
)
from app.services.journal_posting_service import JournalPostingService
from app.services.journal_reversal_service import JournalReversalService
from app.services.journal_service import JournalService

router = APIRouter(
    prefix="/journals",
    tags=["Journal Management"],
)


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Create journal entry",
    description=(
        "Creates a draft journal entry. Supports the `Idempotency-Key` header "
        "to safely retry duplicate submissions."
    ),
    responses={
        201: {"description": "Journal created."},
        **STANDARD_RESPONSES,
    },
)
def create_journal(
    journal: JournalCreate,
    db: Session = Depends(get_db),
    service: JournalService = Depends(get_journal_service),
):
    result = service.create(db, journal)
    return to_success(JournalResponse.model_validate(result.data), result.message)


@router.get(
    "/",
    summary="List journal entries",
    description="Returns a paginated, filterable, and searchable list of journals.",
    responses={
        200: {
            "description": "Journals retrieved.",
            "content": {
                "application/json": {
                    "example": paginated_example([], total_records=0)
                }
            },
        },
        **STANDARD_RESPONSES,
    },
)
def get_journals(
    db: Session = Depends(get_db),
    service: JournalService = Depends(get_journal_service),
    filters: JournalListFilter = Depends(journal_filter_params),
):
    result = service.query(db, filters)
    return to_paginated(
        result,
        "Journals retrieved successfully.",
        JournalResponse.model_validate,
    )


@router.get(
    "/{journal_id}",
    summary="Get journal entry",
    description="Returns a single journal entry with lines.",
    responses={200: {"description": "Journal retrieved."}, **STANDARD_RESPONSES},
)
def get_journal(
    journal_id: int,
    db: Session = Depends(get_db),
    service: JournalService = Depends(get_journal_service),
):
    journal = service.get_by_id(db, journal_id)
    return to_success(
        JournalResponse.model_validate(journal),
        "Journal retrieved successfully.",
    )


@router.put(
    "/{journal_id}",
    summary="Update journal entry",
    description="Updates a draft journal entry.",
    responses={200: {"description": "Journal updated."}, **STANDARD_RESPONSES},
)
def update_journal(
    journal_id: int,
    journal: JournalUpdate,
    db: Session = Depends(get_db),
    service: JournalService = Depends(get_journal_service),
):
    result = service.update(db, journal_id, journal)
    return to_success(JournalResponse.model_validate(result.data), result.message)


@router.delete(
    "/{journal_id}",
    summary="Delete journal entry",
    description="Deletes a draft journal entry.",
    responses={200: {"description": "Journal deleted."}, **STANDARD_RESPONSES},
)
def delete_journal(
    journal_id: int,
    db: Session = Depends(get_db),
    service: JournalService = Depends(get_journal_service),
):
    result = service.delete(db, journal_id)
    return to_success(result.data, result.message)


@router.post(
    "/{journal_id}/post",
    summary="Post journal entry",
    description="Posts a balanced draft journal to the general ledger.",
    responses={200: {"description": "Journal posted."}, **STANDARD_RESPONSES},
)
def post_journal(
    journal_id: int,
    db: Session = Depends(get_db),
    posting_service: JournalPostingService = Depends(get_journal_posting_service),
):
    result = posting_service.post(db, journal_id)
    return to_success(JournalResponse.model_validate(result.data), result.message)


@router.post(
    "/{journal_id}/reverse",
    summary="Reverse journal entry",
    description="Creates a reversal entry for a posted journal.",
    responses={200: {"description": "Journal reversed."}, **STANDARD_RESPONSES},
)
def reverse_journal(
    journal_id: int,
    db: Session = Depends(get_db),
    reversal_service: JournalReversalService = Depends(get_journal_reversal_service),
):
    result = reversal_service.reverse(db, journal_id)
    return to_success(JournalResponse.model_validate(result.data), result.message)
