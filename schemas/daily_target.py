from uuid import UUID

from pydantic import BaseModel, Field


class DailyTargetRequestSchema(BaseModel):
    date: int = Field(..., gt=0)
    daily_target: int = Field(..., gt=0)


class DailyTargetFilters(BaseModel):
    date: int | None = Field(None, description="Filter by exact date (UNIX timestamp)")
    start_date: int | None = Field(None, description="Filter by start date (UNIX timestamp)")
    end_date: int | None = Field(None, description="Filter by end date (UNIX timestamp)")
    min_daily_target: int | None = Field(None, description="Filter by minimum daily target")
    max_daily_target: int | None = Field(None, description="Filter by maximum daily target")


class DailyTargetResponseSchema(BaseModel):
    id: UUID
    date: int | None
    daily_target: int
