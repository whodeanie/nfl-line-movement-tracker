"""One-shot poll. Useful for smoke testing the API key and store wiring."""
from __future__ import annotations

import logging

from src.config import Settings
from src.odds_client import OddsClient
from src.store import insert_snapshots, make_engine

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("poll_once")


def main() -> None:
    settings = Settings.from_env()
    client = OddsClient(settings)
    engine = make_engine(settings.db_path)

    resp = client.fetch()
    inserted = insert_snapshots(engine, resp.data)
    log.info(
        "inserted %s rows. requests_used=%s remaining=%s",
        inserted,
        resp.requests_used,
        resp.requests_remaining,
    )


if __name__ == "__main__":
    main()
