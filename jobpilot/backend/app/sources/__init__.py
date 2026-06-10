"""Source registry. Build the list of enabled sources from settings."""
from ..config import Settings
from .adzuna import AdzunaSource
from .base import JobSource, NormalizedJob
from .themuse import TheMuseSource
from .usajobs import USAJobsSource

__all__ = ["build_sources", "JobSource", "NormalizedJob"]


def build_sources(settings: Settings) -> list[JobSource]:
    candidates = [
        AdzunaSource(settings.adzuna_app_id, settings.adzuna_app_key, settings.adzuna_country),
        USAJobsSource(settings.usajobs_api_key, settings.usajobs_email),
        TheMuseSource(settings.themuse_api_key),
    ]
    return [s for s in candidates if s.enabled()]
