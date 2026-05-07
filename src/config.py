"""
Centralised config loaded from environment variables (and `.env` if present).
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    odds_api_key: str
    region: str
    sport: str
    db_path: str
    poll_interval_minutes: int

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            odds_api_key=os.getenv("ODDS_API_KEY", ""),
            region=os.getenv("ODDS_API_REGION", "us"),
            sport=os.getenv("ODDS_API_SPORT", "americanfootball_nfl"),
            db_path=os.getenv("DB_PATH", "lines.db"),
            poll_interval_minutes=int(os.getenv("POLL_INTERVAL_MINUTES", "10")),
        )


SUPPORTED_BOOKS: tuple[str, ...] = (
    "draftkings",
    "fanduel",
    "betmgm",
    "caesars",
)


SUPPORTED_MARKETS: tuple[str, ...] = (
    "spreads",
    "totals",
    "h2h",  # moneyline
)
