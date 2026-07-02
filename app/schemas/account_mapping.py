from pydantic import BaseModel, ConfigDict, Field


class AccountMappingCreate(BaseModel):
    source: str = Field(..., max_length=50)
    category: str = Field(..., max_length=100)
    sub_category: str | None = Field(default=None, max_length=100)
    payment_mode: str | None = Field(default=None, max_length=50)
    debit_account_id: int
    credit_account_id: int
    is_active: bool = True


class AccountMappingUpdate(BaseModel):
    source: str | None = Field(default=None, max_length=50)
    category: str | None = Field(default=None, max_length=100)
    sub_category: str | None = Field(default=None, max_length=100)
    payment_mode: str | None = Field(default=None, max_length=50)
    debit_account_id: int | None = None
    credit_account_id: int | None = None
    is_active: bool | None = None


class AccountMappingResponse(BaseModel):
    id: int
    source: str
    category: str
    sub_category: str | None
    payment_mode: str | None
    debit_account_id: int
    credit_account_id: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
