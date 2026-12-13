"""SQLite flashcard store with built-in SQL & Networking revision decks."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from sm2_spaced_repetition.models import CardCreate, Flashcard, ReviewOutcome
from sm2_spaced_repetition.services.sm2 import sm2_next_schedule

STARTER_CARDS: tuple[tuple[str, str, str], ...] = (
    (
        "sql",
        "Difference between WHERE and HAVING in SQL?",
        "WHERE filters rows before GROUP BY aggregation; HAVING filters groups after aggregation.",
    ),
    (
        "sql",
        "What does a LEFT JOIN return when there is no match in the right table?",
        "Every row from the left table paired with NULL values for the right table's columns.",
    ),
    (
        "sql",
        "What is a covering index?",
        "An index containing all columns needed by a query so the engine skips table lookups.",
    ),
    (
        "networking",
        "Walk through the TCP 3-way handshake.",
        "Client sends SYN -> Server replies SYN-ACK -> Client sends ACK.",
    ),
    (
        "networking",
        "Contrast TCP vs UDP in one sentence.",
        "TCP is connection-oriented and reliable/ordered; UDP is connectionless and low-latency.",
    ),
    (
        "networking",
        "What is the purpose of ARP (Address Resolution Protocol)?",
        "Maps a known IPv4 address on a local subnet to its link-layer MAC address.",
    ),
)


class FlashcardStore:
    """Thread-safe SQLite flashcard repository and SM-2 review tracker."""

    def __init__(self, db_path: Path | str, seed_starters: bool = True) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        if seed_starters:
            self._seed_if_empty()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS flashcards (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    deck TEXT NOT NULL,
                    front TEXT NOT NULL,
                    back TEXT NOT NULL,
                    repetitions INTEGER NOT NULL DEFAULT 0,
                    interval_days INTEGER NOT NULL DEFAULT 0,
                    easiness_factor REAL NOT NULL DEFAULT 2.5,
                    due_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS review_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    card_id INTEGER NOT NULL REFERENCES flashcards(id) ON DELETE CASCADE,
                    quality INTEGER NOT NULL,
                    reviewed_at TEXT NOT NULL
                );
                """
            )

    def _seed_if_empty(self) -> None:
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            cnt = conn.execute("SELECT COUNT(*) AS c FROM flashcards").fetchone()
            if cnt and int(cnt["c"]) == 0:
                conn.executemany(
                    "INSERT INTO flashcards (deck, front, back, due_at) VALUES (?, ?, ?, ?)",
                    [(deck, front, back, now) for deck, front, back in STARTER_CARDS],
                )

    @staticmethod
    def _row_to_card(row: sqlite3.Row) -> Flashcard:
        return Flashcard(
            id=int(row["id"]),
            deck=str(row["deck"]),
            front=str(row["front"]),
            back=str(row["back"]),
            repetitions=int(row["repetitions"]),
            interval_days=int(row["interval_days"]),
            easiness_factor=float(row["easiness_factor"]),
            due_at=str(row["due_at"]),
        )

    def add_card(self, payload: CardCreate) -> Flashcard:
        now = datetime.now(UTC).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO flashcards (deck, front, back, due_at) VALUES (?, ?, ?, ?)",
                (payload.deck.strip().lower(), payload.front.strip(), payload.back.strip(), now),
            )
            cid = int(cur.lastrowid)
        return self.get_card(cid)

    def get_card(self, card_id: int) -> Flashcard:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM flashcards WHERE id = ?", (card_id,)).fetchone()
        if row is None:
            raise KeyError(f"Card #{card_id} not found")
        return self._row_to_card(row)

    def list_decks(self) -> dict[str, int]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT deck, COUNT(*) AS total FROM flashcards GROUP BY deck ORDER BY deck"
            ).fetchall()
        return {str(r["deck"]): int(r["total"]) for r in rows}

    def get_due_cards(
        self, deck: str | None = None, as_of: datetime | None = None
    ) -> list[Flashcard]:
        cutoff = (as_of or datetime.now(UTC)).isoformat()
        with self._connect() as conn:
            if deck:
                rows = conn.execute(
                    """
                    SELECT * FROM flashcards
                    WHERE lower(deck) = lower(?) AND due_at <= ?
                    ORDER BY due_at ASC, id ASC
                    """,
                    (deck.strip(), cutoff),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM flashcards WHERE due_at <= ? ORDER BY due_at ASC, id ASC",
                    (cutoff,),
                ).fetchall()
        return [self._row_to_card(r) for r in rows]

    def submit_review(
        self, card_id: int, quality: int, review_time: datetime | None = None
    ) -> ReviewOutcome:
        card = self.get_card(card_id)
        now = review_time or datetime.now(UTC)
        reps, interval, ef, due_iso = sm2_next_schedule(
            quality=quality,
            repetitions=card.repetitions,
            interval_days=card.interval_days,
            easiness_factor=card.easiness_factor,
            review_time=now,
        )
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE flashcards
                SET repetitions = ?, interval_days = ?, easiness_factor = ?, due_at = ?
                WHERE id = ?
                """,
                (reps, interval, ef, due_iso, card.id),
            )
            conn.execute(
                "INSERT INTO review_history (card_id, quality, reviewed_at) VALUES (?, ?, ?)",
                (card.id, quality, now.isoformat()),
            )
        updated = self.get_card(card.id)
        return ReviewOutcome(card=updated, next_interval_days=interval, new_easiness_factor=ef)
