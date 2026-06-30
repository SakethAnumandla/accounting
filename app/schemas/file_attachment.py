from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FileAttachmentResponse(BaseModel):
    id: int
    journal_id: int
    file_name: str
    original_name: str
    file_path: str
    file_size: int
    mime_type: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
