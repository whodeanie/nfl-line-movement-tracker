"""
Plotly Dash dashboard. Reads the snapshots table and renders:
  * a table of tonight's games
  * a line chart of spread history per selected game
  * the latest reverse line movement signals
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, dash_table, dcc, html
from sqlalchemy.orm import Session

from src.config import Settings
from src.store import Snapshot, make_engine

settings = Settings.from_env()
engine = make_engine(settings.db_path)

app = Dash(__name__)
app.title = "NFL Line Movement Tracker"


def _games_today() -> pd.DataFrame:
    """Distinct games with a kickoff in the next 24 hours."""
    now = datetime.utcnow()
    cutoff = now + timedelta(hours=24)
    with Session(engine) as s:
        rows = (
            s.query(Snapshot)
            .filter(Snapshot.commence_time.between(now, cutoff))
            .all()
        )
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(
        [
            {
                "game_id": r.game_id,
                "matchup": f"{r.away_team} @ {r.home_team}",
                "kickoff": r.commence_time,
            }
            for r in rows
        ]
    ).drop_duplicates("game_id")
    return df


def _history(game_id: str) -> pd.DataFrame:
    with Session(engine) as s:
        rows = (
            s.query(Snapshot)
            .filter(Snapshot.game_id == game_id, Snapshot.market == "spreads")
            .order_by(Snapshot.ts.asc())
            .all()
        )
    return pd.DataFrame(
        [
            {
                "ts": r.ts,
                "book": r.book,
                "side": r.outcome_name,
                "point": r.point,
            }
            for r in rows
        ]
    )


app.layout = html.Div(
    [
        html.H2("NFL line movement"),
        html.P(
            "Educational analytics. Not financial advice.",
            style={"color": "#a67340"},
        ),
        dcc.Dropdown(id="game", placeholder="Pick a game"),
        dcc.Graph(id="movement-chart"),
        dash_table.DataTable(id="games-table", page_size=10),
        dcc.Interval(id="refresh", interval=60_000),
    ],
    style={"fontFamily": "Inter, system-ui, sans-serif", "padding": "24px"},
)


@app.callback(
    Output("games-table", "data"),
    Output("game", "options"),
    Input("refresh", "n_intervals"),
)
def _refresh(_n):
    df = _games_today()
    if df.empty:
        return [], []
    options = [{"label": r.matchup, "value": r.game_id} for r in df.itertuples()]
    return df.to_dict("records"), options


@app.callback(Output("movement-chart", "figure"), Input("game", "value"))
def _draw(game_id):
    if not game_id:
        return px.line(title="Pick a game above")
    df = _history(game_id)
    if df.empty:
        return px.line(title="No history yet")
    return px.line(df, x="ts", y="point", color="side", line_dash="book", title="Spread over time")


if __name__ == "__main__":
    app.run(debug=True, port=8050)
