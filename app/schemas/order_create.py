from pydantic import BaseModel, Field


class PlaceOrderRequest(BaseModel):
    """Bizwy placeOrderNew.php cart/add payload."""

    loggedin_user_id: int | None = None
    company_id: int | None = None
    branch_id: int = Field(default=18, ge=1)
    lob_id: int = Field(default=1, ge=1)
    customer_id: int | None = None
    flag: str = "ADD"
    product_id: int = Field(..., ge=1)
    product_quantity: int = Field(default=1, ge=1)


class ConfirmOrderRequest(BaseModel):
    """Bizwy Laravel order confirm payload."""

    company_id: int | None = None
    branch_id: int = Field(default=18, ge=1)
    customer_id: int | None = None
    executive_id: int | None = None
    order_id: int = Field(..., ge=1)
    lob_id: int = Field(default=1, ge=1)
    payment_mode_id: int = Field(default=1, ge=1)
    payment_reference: str | None = None
    appointment_id: int | None = None
    loyalty_program_id: int | None = None
    loyalty_reward_id: int | None = None


class CreateCompleteOrderRequest(BaseModel):
    """Add item to cart then confirm order in one step."""

    loggedin_user_id: int | None = None
    company_id: int | None = None
    branch_id: int = Field(default=18, ge=1)
    lob_id: int = Field(default=1, ge=1)
    customer_id: int | None = None
    executive_id: int | None = None
    product_id: int = Field(..., ge=1)
    product_quantity: int = Field(default=1, ge=1)
    payment_mode_id: int = Field(default=1, ge=1)
    payment_reference: str | None = None
