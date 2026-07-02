from pydantic import BaseModel, ConfigDict, Field


class OrderSyncResponse(BaseModel):
    id: int
    order_id: int
    journal_id: int | None
    sync_status: str
    synced_at: str | None = None
    retry_count: int
    error_message: str | None = None

    model_config = ConfigDict(from_attributes=True)


class OrderSyncSummaryResponse(BaseModel):
    total: int
    processed: int
    skipped: int
    failed: int
    errors: list[str] = Field(default_factory=list)
