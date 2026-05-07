# nfl-line-movement-tracker

Polls NFL betting lines from multiple sportsbooks via the Odds API free tier, stores
the full history in SQLite, and surfaces "reverse line movement" signals: cases where
the line moves opposite to the public betting percentage. Reverse line movement is the
canonical sharp money proxy in betting market literature.

> Educational analytics tool. Not financial advice. Past performance does not predict
> future results.

## Why I built this

Sharp action is the closest thing to alpha in betting markets, and detecting it is a
classic time series and data engineering problem: poll a flaky external API on a
schedule, persist deltas, render a live dashboard, never lose history when the
process restarts. It also forces honest thinking about state, idempotency, and
backfill, the same skills any production AI pipeline needs.

## What it does

1. Polls Odds API every 10 minutes for current NFL spreads, totals, and moneylines
   across DraftKings, FanDuel, BetMGM, and Caesars.
2. Writes every snapshot to SQLite with a schema that supports point-in-time queries.
3. Computes line movement deltas between consecutive snapshots.
4. Flags reverse line movement: line shifts toward the side getting fewer bets, the
   classic public-vs-sharp divergence pattern.
5. Plotly Dash dashboard renders tonight's slate with the deltas, public %, and
   alert chips.

## Cost note

The Odds API free tier allows 500 requests per month. Polling every 10 minutes for
10 hours of NFL game days, paying attention to single sport queries, fits inside
the free quota. If you scale this past one sport you'll want a paid tier; flagged
in the README so the user knows upfront.

## Technical interesting bits

* **Snapshot schema, not last write wins.** Every poll appends a new row; nothing is
  overwritten. The line history is queryable for backtesting any rule retroactively.
* **APScheduler with a SQLAlchemy job store.** Survives restart; if the process dies
  mid-night, the next launch picks up where it left off without double scheduling.
* **Reverse line movement detector with a hysteresis threshold.** A half-point shift
  with 60% public on the other side is interesting; a half-point shift with 52%
  public is noise. The detector requires both movement and divergence to fire.
* **Dash app reads the snapshot table directly.** No middle tier; the dashboard is
  a thin SQL query plus Plotly. Refresh is server-side every minute.

## Run it locally

Requires Python 3.11+ and an Odds API key (`ODDS_API_KEY` in `.env`, free signup at
the-odds-api.com).

```bash
pip install -r requirements.txt
cp .env.example .env       # paste your API key
python -m src.poll_once    # one-shot smoke test
python -m src.scheduler    # starts the every 10 minute poller
python -m src.dashboard    # starts Plotly Dash on :8050
```

## Sample output

Console alert when reverse line movement fires:

```
[2026-01-12 19:14:02] RLM ALERT: BUF @ KC spread
  line moved: -2.5 -> -3.5 (toward KC)
  public %:   71% on BUF
  divergence: line shifting toward the unpopular side
```

## Project layout

```
src/
  config.py             # env loading, sportsbook list
  odds_client.py        # The Odds API wrapper
  store.py              # SQLite snapshot table + queries
  detector.py           # reverse line movement logic
  scheduler.py          # APScheduler entrypoint
  poll_once.py          # one-shot poll for testing
  dashboard.py          # Plotly Dash app
tests/                  # pytest suite
```

## Disclaimer

Educational analytics. Not financial advice. Detection of sharp money signals does
not imply profitability; sportsbooks adjust faster than the average bettor can act.
