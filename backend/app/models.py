from typing import Literal

from pydantic import BaseModel, Field


class BBox(BaseModel):
    page: int
    x0: float
    y0: float
    x1: float
    y1: float


class Swimmer(BaseModel):
    id: str
    name: str
    team: str | None = None
    confidence: float | None = None


class Team(BaseModel):
    id: str
    name: str
    swimmer_count: int = 0


class ExtractionResult(BaseModel):
    swimmers: list[Swimmer]
    teams: list[Team]


class Selection(BaseModel):
    kind: Literal["swimmer", "team"]
    id: str
    color: str = Field(default="#FFEB3B", pattern=r"^#[0-9A-Fa-f]{6}$")


class ExtractRequest(BaseModel):
    pdf_url: str
    program_id: str


class HighlightRequest(BaseModel):
    program_id: str
    selections: list[Selection]


class HighlightResult(BaseModel):
    highlighted_pdf_url: str
    annotation_count: int


class ExtractedSpan(BaseModel):
    """A piece of text on a page with its bounding box. Used for diagnostics."""

    text: str
    bbox: BBox
