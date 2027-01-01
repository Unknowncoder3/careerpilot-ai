from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=240)
    company: str = Field(min_length=1, max_length=200)
    location: str = Field(default="Not specified", max_length=240)
    description: str = Field(default="", max_length=30000)
    required_skills: list[str] = Field(default_factory=list, max_length=100)
    employment_type: str | None = Field(default=None, max_length=80)
    experience_level: str | None = Field(default=None, max_length=80)
    salary_min: int | None = Field(default=None, ge=0)
    salary_max: int | None = Field(default=None, ge=0)
    salary_period: str = Field(default="yearly", pattern="^(yearly|monthly)$")
    currency: str = Field(default="INR", max_length=8)
    source: str = Field(default="Manual", max_length=80)
    source_url: str | None = Field(default=None, max_length=1000)
    posted_at: datetime | None = None

    @model_validator(mode="after")
    def validate_salary_range(self):
        if self.salary_min is not None and self.salary_max is not None and self.salary_min > self.salary_max:
            raise ValueError("salary_min cannot be greater than salary_max")
        return self


class JobRead(BaseModel):
    id: UUID
    title: str
    company: str
    location: str
    description: str
    required_skills: str
    employment_type: str | None
    experience_level: str | None
    salary_min: int | None
    salary_max: int | None
    salary_period: str
    currency: str
    source: str
    source_url: str | None
    posted_at: datetime | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class JobMatchRead(BaseModel):
    job: JobRead
    score: int
    skills_score: int
    role_score: int
    location_score: int
    experience_score: int
    salary_score: int
    matched_skills: list[str]
    missing_skills: list[str]
    recommendation: str
    explanation: str


class JobListRead(BaseModel):
    total: int
    items: list[JobMatchRead]
