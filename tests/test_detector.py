"""Tests for the reverse line movement detector."""
from __future__ import annotations

from src.detector import RLMConfig, detect


def test_fires_when_line_moves_against_public() -> None:
    sig = detect(
        line_before=-2.5,
        line_after=-3.5,
        public_pct_on_side=0.30,
        game_id="g1",
        market="spreads",
        side="KC",
    )
    assert sig.fired is True


def test_does_not_fire_when_movement_too_small() -> None:
    sig = detect(
        line_before=-3.0,
        line_after=-3.2,
        public_pct_on_side=0.30,
        game_id="g1",
        market="spreads",
        side="KC",
        cfg=RLMConfig(min_move=0.5),
    )
    assert sig.fired is False


def test_does_not_fire_when_public_is_with_the_move() -> None:
    sig = detect(
        line_before=-2.5,
        line_after=-3.5,
        public_pct_on_side=0.70,
        game_id="g1",
        market="spreads",
        side="KC",
    )
    assert sig.fired is False
