from typing import Any

from pydantic import BaseModel


class InspectionResponse(BaseModel):
    status: str
    hostname: str
    collected_at: str
    checks: dict[str, Any]
    analysis: str
    model: str
    model_called: bool


class RawInspectionResponse(BaseModel):
    status: str
    hostname: str
    collected_at: str
    checks: dict[str, Any]
