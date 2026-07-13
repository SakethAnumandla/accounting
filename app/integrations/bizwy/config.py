from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.config import _resolve_env_files


class BizwySettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_resolve_env_files(),
        extra="ignore",
    )

    api_base_url: str = Field(
        alias="BIZWY_API_BASE_URL",
    )

    timeout: int = Field(
        default=30,
        alias="BIZWY_TIMEOUT",
    )

    max_retries: int = Field(
        default=3,
        alias="BIZWY_MAX_RETRIES",
    )

    sync_batch_size: int = Field(
        default=100,
        alias="BIZWY_SYNC_BATCH_SIZE",
    )

    user_id: int = Field(
        alias="BIZWY_USER_ID",
    )

    company_id: int = Field(
        alias="BIZWY_COMPANY_ID",
    )

    api_key: str | None = Field(
        default=None,
        alias="BIZWY_API_KEY",
    )

    orders_api_base_url: str = Field(
        default="https://business.bizwy.in/v2",
        alias="BIZWY_ORDERS_API_BASE_URL",
    )

    mobile: str | None = Field(
        default=None,
        alias="BIZWY_MOBILE",
    )

    password: str | None = Field(
        default=None,
        alias="BIZWY_PASSWORD",
    )

    branch_id: int = Field(
        default=18,
        alias="BIZWY_BRANCH_ID",
    )

    lob_id: int = Field(
        default=1,
        alias="BIZWY_LOB_ID",
    )


bizwy_settings = BizwySettings()
