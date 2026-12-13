"""Domain schemas for SM-2 flashcards and review scheduling."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CardCreate(BaseModel):
    """Payload to create a new flashcard in a deck."""

    deck: str = Field(min_length=1, max_length=60)
    front: str = Field(min_length=1, max_length=500)
    back: str = Field(min_length=1, max_length=1000)


class Flashcard(BaseModel):
    """Stored flashcard with SM-2 scheduling metadata."""

    id: int
    deck: str
    front: str
    back: str
    repetitions: int
    interval_days: int
    easiness_factor: float
    due_at: str


class ReviewInput(BaseModel):
    """Recall rating on the SM-2 0..5 scale."""

    card_id: int
    quality: int = Field(ge=0, le=5)


class ReviewOutcome(BaseModel):
    """Updated scheduling parameters after reviewing a card."""

    card: Flashcard
    next_interval_days: int
    new_easiness_factor: float
