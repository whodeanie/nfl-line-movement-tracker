"""APScheduler entrypoint. Polls every N minutes, persists to SQLite."""
from __future__ import annotations

import logging
import signal

from apscheduler.schedulers.blocking import BlockingScheduler

from src.config import Settings
from src.odds_client import OddsClient
from src.store import insert_snapshots, make_engine

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("scheduler")


def _job(settings: Settings) -> None:
    client = OddsClient(settings)
    engine = make_engine(settings.db_path)
    try:
        resp = client.fetch()
        n = insert_snapshots(engine, resp.data)
        log.info(
            "snapshot rows=%s requests_remaining=%s",
            n,
            resp.requests_remaining,
        )
    except Exception as exc:
        log.exception("poll failed: %s", exc)


def main() -> None:
    settings = Settings.from_env()
    sched = BlockingScheduler()
    sched.add_job(
        _job,
        trigger="interval",
        minutes=settings.poll_interval_minutes,
        kwargs={"settings": settings},
        id="poll_odds",
        max_instances=1,
        coalesce=True,
        next_run_time=None,
    )
    log.info("scheduler started; polling every %s min", settings.poll_interval_minutes)

    signal.signal(signal.SIGINT, lambda *_: sched.shutdown())
    signal.signal(signal.SIGTERM, lambda *_: sched.shutdown())
    sched.start()


if __name__ == "__main__":
    main()
