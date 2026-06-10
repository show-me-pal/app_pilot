"""The Muse job search client.

Docs: https://www.themuse.com/developers/api/v2
Auth: optional api_key (raises rate limit to ~3600/hr). Works without a key
at a lower limit.
Endpoint: GET https://www.themuse.com/api/public/jobs
"""
from __future__ import annotations
import re
from datetime import datetime

import httpx

from .base import JobSource, NormalizedJob

BASE = "https://www.themuse.com/api/public/jobs"
_TAG = re.compile(r"<[^>]+>")


class TheMuseSource(JobSource):
    name = "themuse"

    def __init__(self, api_key: str = ""):
        self.api_key = api_key

    def enabled(self) -> bool:
        # Works without a key; always considered enabled.
        return True

    def search(self, keywords: list[str], location: str | None, limit: int) -> list[NormalizedJob]:
        params: dict = {"page": 0}
        if location:
            params["location"] = location
        if self.api_key:
            params["api_key"] = self.api_key

        with httpx.Client(timeout=30) as client:
            resp = client.get(BASE, params=params)
            resp.raise_for_status()
            data = resp.json()

        kw = [k.lower() for k in keywords]
        jobs: list[NormalizedJob] = []
        for item in data.get("results", []):
            title = item.get("name", "").strip()
            # The Muse has no keyword filter param, so filter client-side.
            haystack = (title + " " + (item.get("contents") or "")).lower()
            if kw and not any(k in haystack for k in kw):
                continue
            posted = None
            if item.get("publication_date"):
                try:
                    posted = datetime.fromisoformat(item["publication_date"].replace("Z", "+00:00"))
                except ValueError:
                    posted = None
            locs = ", ".join(l.get("name", "") for l in item.get("locations", [])) or None
            refs = item.get("refs", {}) or {}
            jobs.append(
                NormalizedJob(
                    source=self.name,
                    source_job_id=str(item["id"]),
                    title=title,
                    company=(item.get("company") or {}).get("name"),
                    location=locs,
                    remote=bool(locs and "remote" in locs.lower()),
                    description=_TAG.sub("", item.get("contents") or "")[:8000],
                    apply_url=refs.get("landing_page", ""),
                    posted_at=posted,
                )
            )
            if len(jobs) >= limit:
                break
        return jobs
