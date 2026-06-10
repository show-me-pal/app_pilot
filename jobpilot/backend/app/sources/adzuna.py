"""Adzuna job search client.

Docs: https://developer.adzuna.com/
Auth: free app_id + app_key. No hard rate limit for reasonable use.
Endpoint: GET /v1/api/jobs/{country}/search/{page}
"""
from __future__ import annotations
from datetime import datetime

import httpx

from .base import JobSource, NormalizedJob

BASE = "https://api.adzuna.com/v1/api/jobs"


class AdzunaSource(JobSource):
    name = "adzuna"

    def __init__(self, app_id: str, app_key: str, country: str = "us"):
        self.app_id = app_id
        self.app_key = app_key
        self.country = country

    def enabled(self) -> bool:
        return bool(self.app_id and self.app_key)

    def search(self, keywords: list[str], location: str | None, limit: int) -> list[NormalizedJob]:
        if not self.enabled():
            return []
        params = {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "what": " ".join(keywords) if keywords else "",
            "results_per_page": min(limit, 50),
            "content-type": "application/json",
        }
        if location:
            params["where"] = location

        url = f"{BASE}/{self.country}/search/1"
        with httpx.Client(timeout=30) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

        jobs: list[NormalizedJob] = []
        for item in data.get("results", []):
            posted = None
            if item.get("created"):
                try:
                    posted = datetime.fromisoformat(item["created"].replace("Z", "+00:00"))
                except ValueError:
                    posted = None
            jobs.append(
                NormalizedJob(
                    source=self.name,
                    source_job_id=str(item["id"]),
                    title=item.get("title", "").strip(),
                    company=(item.get("company") or {}).get("display_name"),
                    location=(item.get("location") or {}).get("display_name"),
                    salary_min=int(item["salary_min"]) if item.get("salary_min") else None,
                    salary_max=int(item["salary_max"]) if item.get("salary_max") else None,
                    description=item.get("description"),
                    apply_url=item.get("redirect_url", ""),
                    posted_at=posted,
                )
            )
        return jobs
