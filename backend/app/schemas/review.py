
from typing import Literal

from pydantic import BaseModel, Field, field_validator


SupportedLanguage = Literal[
    "python",
    "javascript",
    "typescript",
    "java",
    "c",
    "cpp",
    "csharp",
    "go",
    "php",
    "ruby",
    "rust"
]


FindingSeverity = Literal[
    "critical",
    "high",
    "medium",
    "low",
    "info"
]


FindingSource = Literal[
    "groq",
    "sonarqube",
    "both"
]


class ReviewRequest(BaseModel):
    code: str = Field(
        min_length=1,
        max_length=20000,
        description="Source code to review"
    )

    language: SupportedLanguage = Field(
        default="python",
        description="Programming language"
    )

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Source code cannot be empty.")
        return value


class Finding(BaseModel):
    severity: FindingSeverity

    title: str = Field(
        min_length=1,
        max_length=200
    )

    description: str

    line: int | None = Field(
        default=None,
        ge=1
    )

    suggestion: str

    source: FindingSource = "groq"

    confidence: float = Field(
        default=0.8,
        ge=0.0,
        le=1.0
    )

    rule_id: str | None = None


class AnalysisMetadata(BaseModel):
    groq_success: bool
    sonarqube_success: bool

    groq_findings_count: int = Field(ge=0)

    sonarqube_findings_count: int = Field(ge=0)

    total_findings_count: int = Field(ge=0)

    duplicate_findings_removed: int = Field(
        default=0,
        ge=0
    )


class ReviewResponse(BaseModel):
    summary: str

    findings: list[Finding]

    language: SupportedLanguage

    analysis_metadata: AnalysisMetadata
