"""
Thin client for The Odds API.

Docs: https://the-odds-api.com/liveapi/guides/v4/
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import requests

from src.config import SUPPORTED_BOOKS, SUPPORTED_MARKETS, Settings

log = logging.getLogger(__name__)

API_BASE = "https://api.the-odds-api.com/v4"


@dataclass
class OddsResponse:
    """Wrapper that includes the rate-limit headers along with the payload."""

    data: list[dict[str, Any]]
    requests_used: int
    requests_remaining: int


class OddsClient:
    """The Odds API client. Single sport per instance."""

    def __init__(self, settings: Settings) -> None:
        if not settings.odds_api_key:
            raise RuntimeError("ODDS_API_KEY is not set; copy .env.example to .env")
        self.settings = settings

    def fetch(self) -> OddsResponse:
        url = f"{API_BASE}/sports/{self.settings.sport}/odds"
        params = {
            "apiKey": self.settings.odds_api_key,
            "regions": self.settings.region,
            "markets": ",".join(SUPPORTED_MARKETS),
            "bookmakers": ",".join(SUPPORTED_BOOKS),
            "oddsFormat": "american",
        }
        log.debug("GET %s", url)
        r = requests.get(url, params=params, timeout=15)
        r.raise_for_status()
        used = int(r.headers.get("x-requests-used", "0"))
        remaining = int(r.headers.get("x-requests-remaining", "0"))
        return OddsResponse(data=r.json(), requests_used=used, requests_remaining=remaining)
