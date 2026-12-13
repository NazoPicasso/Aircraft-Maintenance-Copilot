from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["low", "medium", "high", "unknown"]


class DefectReport(BaseModel):
    report_id: str
    text: str
    aircraft_type: str | None = None
    ata_chapter: str | None = None
    component: str | None = None
    symptom: str | None = None
    severity: Severity = "unknown"
    missing_fields: list[str] = Field(default_factory=list)


class Chunk(BaseModel):
    chunk_id: str
    doc_id: str
    section: str = "UNSPECIFIED"
    page: int | None = None
    text: str
    revision: str | None = None
    superseded: bool = False


class Evidence(BaseModel):
    chunk: Chunk
    score: float


class Step(BaseModel):
    order: int
    action: str
    evidence_ids: list[str]


class Plan(BaseModel):
    steps: list[Step] = Field(default_factory=list)


class Verdict(BaseModel):
    supported_steps: list[int] = Field(default_factory=list)
    unsupported_steps: list[int] = Field(default_factory=list)


class GateDecision(BaseModel):
    action: Literal["proceed", "abstain"]
    confidence: float
    reasons: list[str]
