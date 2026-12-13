from typing import Optional
from pydantic import BaseModel, Field, field_validator


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    department: str = Field(default="General", max_length=120)
    description: str = ""
    required_skills: str = ""


class CandidateCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: str = ""
    phone: str = ""
    education: str = ""
    experience_years: float = Field(default=0, ge=0, le=60)
    skills: str = ""
    job_id: Optional[int] = None
    source: str = "Manual entry"
    test_score: Optional[float] = Field(default=None, ge=0, le=100)


class AssessmentCreate(BaseModel):
    # Two items per Big Five domain. This is illustrative, not a validated test.
    answers: list[int] = Field(min_length=10, max_length=10)


class StatusUpdate(BaseModel):
    status: str


class TestScoreUpdate(BaseModel):
    test_score: Optional[float] = Field(default=None, ge=0, le=100)


class ScreeningTestSubmit(BaseModel):
    answers: list[int] = Field(min_length=10, max_length=10)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=180)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Name cannot be empty")
        return value.strip()


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=180)
    password: str = Field(min_length=1, max_length=128)
