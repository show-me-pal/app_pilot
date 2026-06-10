"""Base class for job sources.

Every source returns a list of NormalizedJob dicts so the rest of the app
never has to care which board a posting came from.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class NormalizedJob:
    source: str
    source_job_id: str
    title: str
    apply_url: str
    company: str | None = None
    location: str | None = None
    remote: bool = False
    salary_min: int | None = None
    salary_max: int | None = None
    description: str | None = None
    posted_at: datetime | None = None

    def as_dict(self) -> dict:
        return asdict(self)


class JobSource:
    name: str = "base"

    def enabled(self) -> bool:
        """Whether the source has the credentials it needs."""
        raise NotImplementedError

    def search(self, keywords: list[str], location: str | None, limit: int) -> list[NormalizedJob]:
        raise NotImplementedError
