"""Typer CLI (`sm2`) for studying SQL & networking decks via SM-2."""

from __future__ import annotations

from typing import Annotated

import typer
import uvicorn
from rich.console import Console
from rich.table import Table

from sm2_spaced_repetition.config import load_settings
from sm2_spaced_repetition.models import CardCreate
from sm2_spaced_repetition.services.storage import FlashcardStore
from sm2_spaced_repetition.web import create_app

app = typer.Typer(help="SuperMemo SM-2 spaced repetition flashcards for SQL and networking.")
console = Console()


def _store(db: str | None) -> FlashcardStore:
    return FlashcardStore(load_settings(db_path=db).db_path)


@app.command("due")
def due_cmd(
    deck: Annotated[str | None, typer.Option(help="Filter by deck (sql, networking).")] = None,
    db: Annotated[str | None, typer.Option(help="SQLite flashcard DB path.")] = None,
) -> None:
    """List cards currently due for review."""
    cards = _store(db).get_due_cards(deck=deck)
    table = Table(title=f"Due Flashcards ({len(cards)})")
    table.add_column("ID", justify="right")
    table.add_column("Deck")
    table.add_column("Question")
    table.add_column("Reps", justify="right")
    table.add_column("EF", justify="right")
    for c in cards:
        table.add_row(str(c.id), c.deck, c.front, str(c.repetitions), f"{c.easiness_factor:.2f}")
    console.print(table)


@app.command("review")
def review_cmd(
    card_id: Annotated[int, typer.Argument(help="Flashcard ID.")],
    quality: Annotated[int, typer.Option(help="SM-2 quality rating 0..5.")] = 4,
    db: Annotated[str | None, typer.Option(help="SQLite flashcard DB path.")] = None,
) -> None:
    """Record a recall rating (0..5) and print next scheduled interval."""
    out = _store(db).submit_review(card_id, quality=quality)
    console.print(
        f"[green]Scheduled card #{out.card.id}[/green]: next review in "
        f"{out.next_interval_days} day(s) (EF={out.new_easiness_factor:.2f})"
    )


@app.command("add")
def add_cmd(
    deck: Annotated[str, typer.Option(help="Deck name.")],
    front: Annotated[str, typer.Option(help="Prompt / question.")],
    back: Annotated[str, typer.Option(help="Answer / explanation.")],
    db: Annotated[str | None, typer.Option(help="SQLite flashcard DB path.")] = None,
) -> None:
    """Add a custom flashcard."""
    card = _store(db).add_card(CardCreate(deck=deck, front=front, back=back))
    console.print(f"[green]Added card #{card.id}[/green] to deck '{card.deck}'")


@app.command("serve")
def serve_cmd(
    host: Annotated[str, typer.Option(help="Bind host.")] = "127.0.0.1",
    port: Annotated[int, typer.Option(help="Bind port.")] = 8000,
    db: Annotated[str | None, typer.Option(help="SQLite flashcard DB path.")] = None,
) -> None:
    """Start the FastAPI web flashcard study UI."""
    uvicorn.run(create_app(db_path=db), host=host, port=port)
