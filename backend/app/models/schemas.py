from typing import Literal, Optional
from pydantic import BaseModel, Field


class ParsedLine(BaseModel):
    text: str
    type: Literal["normal", "header", "collision", "graphic", "injection"] = "normal"
    flag_id: Optional[str] = None
    note: Optional[str] = None


class LayoutFlag(BaseModel):
    id: str
    severity: Literal["critical", "warning"]
    title: str
    detail: str
    penalty: int = Field(ge=0, le=50)


class ExactMatch(BaseModel):
    canonical: str
    matched_in_resume: str


class SemanticMatch(BaseModel):
    canonical: str
    resume_term: str
    reason: str


class BulletRewrite(BaseModel):
    id: str
    original: str
    template: str
    placeholder: str = "e.g. 35%"
    jd_tag: str = "Impact / Metrics"


class PIISummary(BaseModel):
    email_count: int = 0
    phone_count: int = 0
    address_count: int = 0
    total: int = 0


class AnalysisResponse(BaseModel):
    id: str
    filename: str
    overall_score: int = Field(ge=0, le=100)
    exact_pct: int = Field(ge=0, le=100)
    semantic_pct: int = Field(ge=0, le=100)
    layout_score: int = Field(ge=0, le=100)
    total_jd_skills: int = 0
    exact_matches: list[ExactMatch] = Field(default_factory=list)
    semantic_matches: list[SemanticMatch] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    layout_flags: list[LayoutFlag] = Field(default_factory=list)
    ats_lines: list[ParsedLine] = Field(default_factory=list)
    redacted_text: str = ""
    pii: PIISummary = Field(default_factory=PIISummary)
    injection_found: bool = False
    rewrites: list[BulletRewrite] = Field(default_factory=list)
    num_pages: int = 1