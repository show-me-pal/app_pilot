"""USAJobs.gov search client.

Docs: https://developer.usajobs.gov/
Auth: free API key in the 'Authorization-Key' header + a User-Agent that is
your contact email (USAJobs requirement).
Endpoint: GET https://data.usajobs.gov/api/search
"""
from __future__ import annotations
from datetime import datetime

import httpx

from .base import JobSource, NormalizedJob

BASE = "https://data.usajobs.gov/api/search"


class USAJobsSource(JobSource):
    name = "usajobs"

    def __init__(self, api_key: str, email: str):
        self.api_key = api_key
        self.email = email

    def enabled(self) -> bool:
        return bool(self.api_key and self.email)

    def search(self, keywords: list[str], location: str | None, limit: int) -> list[NormalizedJob]:
        if not self.enabled():
            return []
        headers = {
            "Host": "data.usajobs.gov",
            "User-Agent": self.email,
            "Authorization-Key": self.api_key,
        }
        params = {
            "Keyword": " ".join(keywords) if keywords else "",
            "ResultsPerPage": min(limit, 50),
        }
        if location:
            params["LocationName"] = location

        with httpx.Client(timeout=30) as client:
            resp = client.get(BASE, params=params, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        jobs: list[NormalizedJob] = []
        items = data.get("SearchResult", {}).get("SearchResultItems", [])
        for wrapper in items:
            d = wrapper.get("MatchedObjectDescriptor", {})
            pay = (d.get("PositionRemuneration") or [{}])[0]
            posted = None
            if d.get("PublicationStartDate"):
                try:
                    posted = datetime.fromisoformat(d["PublicationStartDate"])
                except ValueError:
                    posted = None
            locs = d.get("PositionLocationDisplay")
            jobs.append(
                NormalizedJob(
                    source=self.name,
                    source_job_id=str(d.get("PositionID", wrapper.get("MatchedObjectId", ""))),
                    title=d.get("PositionTitle", "").strip(),
                    company=d.get("OrganizationName"),
                    location=locs,
                    salary_min=int(float(pay["MinimumRange"])) if pay.get("MinimumRange") else None,
                    salary_max=int(float(pay["MaximumRange"])) if pay.get("MaximumRange") else None,
                    description=(d.get("UserArea", {}).get("Details", {}) or {}).get("JobSummary")
                    or d.get("QualificationSummary"),
                    apply_url=d.get("ApplyURI", [d.get("PositionURI", "")])[0],
                    posted_at=posted,
                )
            )
        return jobs
