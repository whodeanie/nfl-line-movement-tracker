"""
Reverse line movement detector.

Definition used here:
  Given two snapshots of the same (game, market, side) separated in time,
  reverse line movement (RLM) fires when:
    1. The line has moved by at least `min_move` points toward side A.
    2. The public bet percentage on side A is below `public_threshold`.

Public percentage data is not in the Odds API free tier. As a stand-in, this
module accepts public_pct as an explicit argument. In production you'd plug in
a scraper or a paid feed. The logic itself is the interesting part.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RLMConfig:
    min_move: float = 0.5
    public_threshold: float = 0.40  # if public on this side is below this, sharp


@dataclass
class RLMSignal:
    game_id: str
    market: str
    side: str
    line_before: float
    line_after: float
    move: float
    public_pct: float
    fired: bool

    def message(self) -> str:
        if not self.fired:
            return f"no signal for {self.game_id} {self.market} {self.side}"
        return (
            f"RLM ALERT: {self.game_id} {self.market}\n"
            f"  side={self.side} line {self.line_before} -> {self.line_after} "
            f"(move={self.move:+.1f})\n"
            f"  public on this side: {self.public_pct:.0%}\n"
            f"  divergence: line shifting toward the unpopular side"
        )


def detect(
    line_before: float,
    line_after: float,
    public_pct_on_side: float,
    *,
    game_id: str,
    market: str,
    side: str,
    cfg: RLMConfig | None = None,
) -> RLMSignal:
    cfg = cfg or RLMConfig()
    move = line_after - line_before
    fired = (
        abs(move) >= cfg.min_move
        and public_pct_on_side < cfg.public_threshold
        and (move > 0)  # simplification: line moved toward this side
    )
    return RLMSignal(
        game_id=game_id,
        market=market,
        side=side,
        line_before=line_before,
        line_after=line_after,
        move=move,
        public_pct=public_pct_on_side,
        fired=fired,
    )
