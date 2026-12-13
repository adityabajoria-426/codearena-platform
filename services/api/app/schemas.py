from datetime import datetime
from typing import Literal
import re
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


class Credentials(StrictModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address")
        return value


class Registration(Credentials):
    name: str = Field(min_length=2, max_length=80)
    handle: str = Field(pattern=r"^[a-z][a-z0-9_]{2,29}$")


class SubmitInput(StrictModel):
    problem_id: int
    source: str = Field(min_length=1, max_length=64000)
    language: Literal["python", "cpp", "java", "sql"]
    mode: Literal["run", "submit"] = "submit"
    contest_id: str | None = None
    assignment_id: str | None = None
    assessment_attempt_id: str | None = None

    @model_validator(mode="after")
    def one_context(self):
        if not self.source.strip() or "\x00" in self.source:
            raise ValueError("Enter non-empty source code without null characters")
        if sum(bool(v) for v in (self.contest_id, self.assignment_id, self.assessment_attempt_id)) > 1:
            raise ValueError("Choose only one contest, assignment, or assessment context")
        return self


class TimedInput(StrictModel):
    title: str = Field(min_length=3, max_length=120)
    problem_ids: list[int] = Field(min_length=1, max_length=30)

    @field_validator("problem_ids")
    @classmethod
    def unique_ids(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Problem IDs must be unique")
        return value


class ContestInput(TimedInput):
    description: str = Field(min_length=10, max_length=2000)
    starts_at: datetime
    ends_at: datetime

    @model_validator(mode="after")
    def valid_window(self):
        if not self.starts_at.tzinfo or not self.ends_at.tzinfo or self.ends_at <= self.starts_at:
            raise ValueError("Use timezone-aware timestamps with the end after the start")
        return self


class ClassroomInput(StrictModel):
    title: str = Field(min_length=3, max_length=120)


class JoinInput(StrictModel):
    code: str = Field(min_length=8, max_length=32)


class AssignmentInput(TimedInput):
    due_at: datetime

    @field_validator("due_at")
    @classmethod
    def aware(cls, value):
        if not value.tzinfo:
            raise ValueError("Include the timezone")
        return value


class TestInput(StrictModel):
    stdin: str = Field(max_length=16000)
    expected: str = Field(max_length=16000)
    sample: bool = False


class ProblemInput(StrictModel):
    visibility: Literal["public", "private"] = "public"
    slug: str = Field(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=80)
    title: str = Field(min_length=3, max_length=120)
    difficulty: Literal["Easy", "Medium", "Hard"]
    topics: list[str] = Field(min_length=1, max_length=5)
    statement: str = Field(min_length=30, max_length=16000)
    constraints: str = Field(min_length=3, max_length=2000)
    starter: dict[str, str]
    hints: list[str] = Field(default_factory=list, max_length=3)
    tests: list[TestInput] = Field(min_length=2, max_length=20)

    @model_validator(mode="after")
    def valid_problem(self):
        if not any(t.sample for t in self.tests) or all(t.sample for t in self.tests):
            raise ValueError("Include at least one sample and one hidden test")
        if any(len(t) > 40 for t in self.topics) or any(len(h) > 1000 for h in self.hints):
            raise ValueError("Topics or hints are too long")
        if not set(self.starter).issubset({"python", "cpp", "java"}) or "python" not in self.starter:
            raise ValueError("Include Python starter code; supported languages are python, cpp, java")
        if any(len(s) > 16000 for s in self.starter.values()):
            raise ValueError("Starter code is too long")
        return self


class AssessmentInput(TimedInput):
    organization: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=10, max_length=2000)
    duration_minutes: int = Field(ge=5, le=240)
    opens_at: datetime
    closes_at: datetime

    @model_validator(mode="after")
    def valid_window(self):
        if not self.opens_at.tzinfo or not self.closes_at.tzinfo or self.closes_at <= self.opens_at:
            raise ValueError("Use timezone-aware timestamps with closing after opening")
        return self


class InviteInput(StrictModel):
    label: str = Field(min_length=2, max_length=80)


class AcceptInviteInput(StrictModel):
    token: str = Field(min_length=40, max_length=100)


class HintInput(StrictModel):
    source: str = Field(max_length=16000)
    language: Literal["python", "cpp", "java", "sql"]
    goal: Literal["concept", "debug", "next-step"] = "next-step"
    consent: Literal[True]
