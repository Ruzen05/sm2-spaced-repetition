"""Pure SuperMemo SM-2 spaced repetition calculation engine."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta


def sm2_next_schedule(
    quality: int,
    repetitions: int,
    interval_days: int,
    easiness_factor: float,
    review_time: datetime | None = None,
) -> tuple[int, int, float, str]:
    """Compute `(repetitions, interval_days, easiness_factor, due_iso)` using SM-2."""
    if quality < 0 or quality > 5:
        raise ValueError("SM-2 quality rating must be between 0 and 5")

    ref = review_time or datetime.now(UTC)

    if quality < 3:
        new_reps = 0
        new_interval = 1
    else:
        if repetitions == 0:
            new_interval = 1
        elif repetitions == 1:
            new_interval = 6
        else:
            new_interval = round(interval_days * easiness_factor)
        new_reps = repetitions + 1

    ef_delta = 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)
    new_ef = round(max(1.3, easiness_factor + ef_delta), 3)
    due_at = (ref + timedelta(days=new_interval)).isoformat()
    return new_reps, new_interval, new_ef, due_at
