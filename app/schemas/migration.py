from datetime import datetime

from pydantic import BaseModel, Field


class MigrationStartRequest(BaseModel):
    target_language_code: str | None = Field(default=None, max_length=16)
    batch_size: int | None = Field(default=None, ge=100, le=10000)


class MigrationStartResponse(BaseModel):
    job_id: int
    status: str


class MigrationProgressResponse(BaseModel):
    job_id: int
    status: str
    target_language_code: str | None
    total_products: int
    processed_products: int
    failed_products: int
    last_processed_id: int
    progress_percent: float
    error_message: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


class BatchResult(BaseModel):
    processed: int
    last_processed_id: int
    has_more: bool
