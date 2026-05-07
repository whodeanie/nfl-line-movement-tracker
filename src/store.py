"""
SQLite snapshot store.

Schema is intentionally append-only. Every poll inserts a new row per
(game, book, market). Time series queries are SELECT WHERE game_id ORDER BY ts.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any, Iterable

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Session


class Base(DeclarativeBase):
    pass


class Snapshot(Base):
    __tablename__ = "snapshots"

    id = Column(Integer, primary_key=True)
    ts = Column(DateTime, nullable=False, index=True)
    game_id = Column(String, nullable=False, index=True)
    home_team = Column(String, nullable=False)
    away_team = Column(String, nullable=False)
    commence_time = Column(DateTime, nullable=False)
    book = Column(String, nullable=False, index=True)
    market = Column(String, nullable=False, index=True)
    outcome_name = Column(String, nullable=False)
    price_american = Column(Integer, nullable=False)
    point = Column(Float, nullable=True)
    raw = Column(Text, nullable=False)


def make_engine(db_path: str):
    """Create the engine and ensure tables exist."""
    engine = create_engine(f"sqlite:///{db_path}", future=True)
    Base.metadata.create_all(engine)
    return engine


def insert_snapshots(engine, payload: Iterable[dict[str, Any]]) -> int:
    """
    Insert one Snapshot row per (game, book, market, outcome) in the payload.
    Returns row count.
    """
    now = dt.datetime.utcnow()
    rows: list[Snapshot] = []
    for game in payload:
        commence = dt.datetime.fromisoformat(game["commence_time"].replace("Z", "+00:00"))
        for bm in game.get("bookmakers", []):
            for mk in bm.get("markets", []):
                for outcome in mk.get("outcomes", []):
                    rows.append(
                        Snapshot(
                            ts=now,
                            game_id=game["id"],
                            home_team=game["home_team"],
                            away_team=game["away_team"],
                            commence_time=commence.replace(tzinfo=None),
                            book=bm["key"],
                            market=mk["key"],
                            outcome_name=outcome["name"],
                            price_american=int(outcome["price"]),
                            point=float(outcome["point"]) if "point" in outcome else None,
                            raw=json.dumps(outcome),
                        )
                    )
    with Session(engine) as s:
        s.add_all(rows)
        s.commit()
    return len(rows)


def latest_for_game(engine, game_id: str) -> list[Snapshot]:
    """Most recent snapshot per (book, market, outcome) for a single game."""
    with Session(engine) as s:
        stmt = (
            select(Snapshot)
            .where(Snapshot.game_id == game_id)
            .order_by(Snapshot.ts.desc())
        )
        return list(s.execute(stmt).scalars())


def history_for_game(engine, game_id: str, market: str = "spreads") -> list[Snapshot]:
    """Full time series for a game and market."""
    with Session(engine) as s:
        stmt = (
            select(Snapshot)
            .where(Snapshot.game_id == game_id, Snapshot.market == market)
            .order_by(Snapshot.ts.asc())
        )
        return list(s.execute(stmt).scalars())
