from typing import Annotated, Literal, TypedDict

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )
    google_api_key: SecretStr = Field(min_length=1)
    adzuna_app_id: SecretStr = Field(min_length=1)
    adzuna_app_key: SecretStr = Field(min_length=1)
    gemini_model: str = "gemini-3.5-flash-lite"


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Term = Annotated[
    str,
    StringConstraints(min_length=1, max_length=90, pattern=r"^[\p{L}\p{N} .+#&,'()/-]+$"),
]
Country = Literal["in", "us", "gb", "ca", "au", "de", "fr"]
CURRENCIES = {
    "in": "INR",
    "us": "USD",
    "gb": "GBP",
    "ca": "CAD",
    "au": "AUD",
    "de": "EUR",
    "fr": "EUR",
}


class Request(Record):
    role: Term | None = None
    location: Term | None = None
    country: Country | None = None
    seniority: Term | None = None
    workplace: Term | None = None
    currency: Term | None = None
    questions: list[Annotated[str, StringConstraints(min_length=4, max_length=180)]] = (
        Field(default_factory=list, max_length=3)
    )


class Variants(Record):
    alternatives: list[Term] = Field(min_length=1, max_length=3)


class Search(Record):
    model_config = ConfigDict(extra="forbid", strict=True)
    title: Term
    location: Term
    country: Country
    days: int = Field(ge=1, le=180)
    pages: int = Field(ge=1, le=5)


class Plan(Record):
    titles: list[Term]
    location: Term
    country: Country
    windows: list[int]
    target: int
    minimum: int
    call_cap: int


class Label(Record):
    id: str
    relevant: bool
    skills: list[Term] = Field(max_length=12)


class Batch(Record):
    rows: list[Label]


class Narrative(Record):
    sentence: (
        Annotated[
            str,
            StringConstraints(
                min_length=15,
                max_length=150,
                pattern=r"^(Ask|Check|Compare|Confirm|Review|Validate|Consider|Clarify|Prioritize|Discuss|Test|Highlight|Verify|Separate|Publish) [a-zA-Z ,'-]+[.]$",
            ),
        ]
        | None
    ) = None
    focus: Literal["employers", "skills", "pay", "volume"]
    advice: Literal[
        "Publish a clear salary range.",
        "Separate required skills from trainable skills.",
        "Highlight the work arrangement in the title.",
        "Verify the budget with local recruiters.",
    ]


class Posting(Record):
    id: str
    title: str
    employer: str
    location: str
    excerpt: str
    date: str | None
    url: str | None
    salary_min: float | None
    salary_max: float | None
    period: str
    currency: str
    pay_source: Literal["reported", "predicted", "unknown"]
    annual: float | None
    skills: list[str] = []
    query: int


class Insight(Record):
    finding: str
    confidence: Literal["High", "Medium", "Low"]
    ids: list[str]
    count: int


class Recommendations(Record):
    title: str
    salary_band: tuple[float, float] | None
    skills: list[str]
    advice: str


class Brief(Record):
    mode: Literal["LIVE", "DEMO - SYNTHETIC"]
    request: Request
    summary: str
    insights: list[Insight]
    recommendations: Recommendations
    outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    reason: str
    metrics: dict
    notes: dict
    evidence: list[Posting]

    @model_validator(mode="after")
    def validate_counts(self):
        ids = {p.id for p in self.evidence}
        if len(ids) != len(self.evidence) or len(ids) != self.metrics["relevant"]:
            raise ValueError("Sample mismatch")
        for i in self.insights:
            if not set(i.ids) <= ids or len(set(i.ids)) != i.count or len(i.ids) != i.count:
                raise ValueError("Unsupported finding")
        return self


class State(TypedDict, total=False):
    raw: str
    history: list[dict]
    request: dict
    plan: dict
    approval: bool
    status: str
    rows: list[dict]
    seen: list[str]
    searches: list[dict]
    counts: dict[str, int]
    warnings: list[str]
    events: list[dict]
    brief: dict
    as_of: str
    pending: list[dict]
    model_name: str
