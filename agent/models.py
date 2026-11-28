from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _string_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return []


def _string_list_or_none(value: Any) -> Any:
    if value is None or value == "":
        return None
    return _string_list(value)


class CategoryRule(BaseModel):
    model_config = ConfigDict(extra="ignore")

    slug: str
    label: str = ""
    threshold: float = 3
    position: int = 99
    keywords: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    daily_limit: int | None = None

    @field_validator("slug", mode="before")
    @classmethod
    def clean_slug(cls, value: Any) -> str:
        return str(value).strip().lower().replace(" ", "-")

    @field_validator("keywords", "topics", "languages", mode="before")
    @classmethod
    def clean_lists(cls, value: Any) -> list[str]:
        return _string_list(value)


class DescriptionRules(BaseModel):
    model_config = ConfigDict(extra="ignore")

    min_words: int = 100
    required_sections: list[str] = Field(default_factory=lambda: ["problem", "architecture", "modules", "how_it_works", "usage"])

    @field_validator("required_sections", mode="before")
    @classmethod
    def clean_sections(cls, value: Any) -> list[str]:
        return _string_list(value)


class MissingDataRules(BaseModel):
    model_config = ConfigDict(extra="ignore")

    store_null: bool = True
    list_missing_fields: bool = True


class Limits(BaseModel):
    model_config = ConfigDict(extra="ignore")

    max_per_run: int = 3
    max_per_day: int = 12
    max_per_category_per_day: dict[str, int] = Field(default_factory=dict)
    run_interval_hours: int = 1


class TrainingProfile(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str = "Training profile"
    include_terms: list[str] = Field(default_factory=list)
    include_topics: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    min_stars: int = 0
    updated_within_months: int | None = None
    licenses: list[str] = Field(default_factory=list)
    owners_include: list[str] = Field(default_factory=list)
    owners_exclude: list[str] = Field(default_factory=list)
    repos_exclude: list[str] = Field(default_factory=list)
    keywords_exclude: list[str] = Field(default_factory=list)
    skip_forks: bool = True
    skip_archived: bool = True
    fields: list[str] = Field(default_factory=lambda: ["name", "link", "installing", "description", "tags", "category", "language", "stars", "license"])
    description_rules: DescriptionRules = Field(default_factory=DescriptionRules)
    limits: Limits = Field(default_factory=Limits)
    missing_data: MissingDataRules = Field(default_factory=MissingDataRules)
    categories: list[CategoryRule] = Field(default_factory=list)

    @field_validator(
        "include_terms", "include_topics", "languages", "licenses", "owners_include",
        "owners_exclude", "repos_exclude", "keywords_exclude", "fields", mode="before",
    )
    @classmethod
    def clean_lists(cls, value: Any) -> list[str]:
        return _string_list(value)


class AgentConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    state: str = "untrained"
    paused: bool = True
    profile: TrainingProfile | None = None
    draft_profile: TrainingProfile | None = None
    categories: list[CategoryRule] = Field(default_factory=list)
    today: dict[str, Any] = Field(default_factory=dict)
    known_links: list[str] = Field(default_factory=list)
    training_version: int | None = None
    last_run: str | None = None
    next_run: str | None = None

    @field_validator("known_links", mode="before")
    @classmethod
    def clean_links(cls, value: Any) -> list[str]:
        return _string_list(value)


class RepoRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str | None = None
    link: str
    installing: list[str] | None = None
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    category: str
    language: str | None = None
    stars: int | None = None
    license: str | None = None
    missing_fields: list[str] = Field(default_factory=list)
    training_version: int | None = None
    collected_at: str | None = None

    @field_validator("tags", "missing_fields", mode="before")
    @classmethod
    def clean_lists(cls, value: Any) -> list[str]:
        return _string_list(value)

    @field_validator("installing", mode="before")
    @classmethod
    def clean_installing(cls, value: Any) -> Any:
        return _string_list_or_none(value)
