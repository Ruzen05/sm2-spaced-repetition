"""Tests for SM-2 scheduling math, starter SQL/networking decks, CLI, and FastAPI."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from sm2_spaced_repetition.cli import app as cli_app
from sm2_spaced_repetition.services.sm2 import sm2_next_schedule
from sm2_spaced_repetition.web import create_app


def test_sm2_progression_and_lapse_reset() -> None:
    now = datetime(2026, 12, 13, 8, 0, tzinfo=UTC)
    reps, interval, ef, _ = sm2_next_schedule(5, 0, 0, 2.5, review_time=now)
    assert (reps, interval) == (1, 1)
    assert ef > 2.5

    reps, interval, ef, _ = sm2_next_schedule(5, reps, interval, ef, review_time=now)
    assert (reps, interval) == (2, 6)

    reps, interval, ef, _ = sm2_next_schedule(4, reps, interval, ef, review_time=now)
    assert reps == 3
    assert interval > 6

    # Lapse (quality < 3) resets repetitions to 0 and interval back to 1 day
    reps, interval, _ef, _ = sm2_next_schedule(1, reps, interval, ef, review_time=now)
    assert (reps, interval) == (0, 1)


def test_cli_starter_decks_and_api_review(tmp_path: Path) -> None:
    db_file = tmp_path / "cards.db"
    runner = CliRunner()

    due_sql = runner.invoke(cli_app, ["due", "--deck", "sql", "--db", str(db_file)])
    assert due_sql.exit_code == 0, due_sql.output
    assert "WHERE and HAVING" in " ".join(due_sql.output.split())

    rev = runner.invoke(cli_app, ["review", "1", "--quality", "5", "--db", str(db_file)])
    assert rev.exit_code == 0, rev.output
    assert "1 day(s)" in " ".join(rev.output.split())

    client = TestClient(create_app(db_path=db_file))
    assert client.get("/health").json() == {"status": "ok"}
    decks = client.get("/api/decks").json()
    assert decks["sql"] == 3
    assert decks["networking"] == 3

    # Card #1 is no longer due immediately; remaining due cards = 5
    due_now = client.get("/api/due").json()
    assert len(due_now) == 5

    res = client.post("/api/review", json={"card_id": 4, "quality": 4})
    assert res.status_code == 200
    assert res.json()["next_interval_days"] == 1
