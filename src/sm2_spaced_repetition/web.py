"""FastAPI interactive study UI and REST API for SM-2 spaced repetition."""

from __future__ import annotations

import html
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from sm2_spaced_repetition.config import load_settings
from sm2_spaced_repetition.models import CardCreate, Flashcard, ReviewInput, ReviewOutcome
from sm2_spaced_repetition.services.storage import FlashcardStore


def create_app(db_path: Path | str | None = None) -> FastAPI:
    """Create the FastAPI spaced-repetition web app."""
    store = FlashcardStore(load_settings(db_path=db_path).db_path)
    app = FastAPI(title="SM-2 Spaced Repetition Engine", version="0.1.0")
    app.state.store = store

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/decks")
    def api_decks() -> dict[str, int]:
        return store.list_decks()

    @app.get("/api/due", response_model=list[Flashcard])
    def api_due(deck: str | None = None) -> list[Flashcard]:
        return store.get_due_cards(deck=deck)

    @app.post("/api/cards", response_model=Flashcard, status_code=201)
    def api_add_card(payload: CardCreate) -> Flashcard:
        return store.add_card(payload)

    @app.post("/api/review", response_model=ReviewOutcome)
    def api_review(payload: ReviewInput) -> ReviewOutcome:
        try:
            return store.submit_review(payload.card_id, payload.quality)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/", response_class=HTMLResponse)
    def study_home(deck: str | None = None) -> str:
        due = store.get_due_cards(deck=deck)
        decks = store.list_decks()
        deck_links = " | ".join(
            f"<a href='/?deck={html.escape(d)}'>{html.escape(d)} ({n})</a>"
            for d, n in decks.items()
        )
        card_html = "<p>All due cards reviewed! Check back tomorrow.</p>"
        if due:
            c = due[0]
            card_html = (
                f"<div><h3>[{html.escape(c.deck)}] Card #{c.id}</h3>"
                f"<p><strong>Q:</strong> {html.escape(c.front)}</p>"
                f"<details><summary>Show Answer</summary><p>{html.escape(c.back)}</p></details>"
                f"</div>"
            )
        return (
            "<!doctype html><html><head><meta charset='utf-8'>"
            "<title>SM-2 Revision Engine</title></head><body>"
            "<h1>SM-2 Spaced Repetition (SQL &amp; Networking)</h1>"
            f"<p>Decks: <a href='/'>All</a> | {deck_links}</p>"
            f"<p>Due now: {len(due)}</p>{card_html}</body></html>"
        )

    return app
