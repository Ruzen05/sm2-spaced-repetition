# SM-2 Spaced Repetition Engine

[![CI](https://github.com/Ruzen05/sm2-spaced-repetition/actions/workflows/ci.yml/badge.svg)](https://github.com/Ruzen05/sm2-spaced-repetition/actions/workflows/ci.yml)

Implements the **SuperMemo SM-2** spaced repetition scheduling algorithm (`easiness_factor`, repetition count, adaptive interval growth, and lapse reset) pre-loaded with **SQL** and **Computer Networking** revision decks, backed by SQLite, a FastAPI flashcard UI, and a Rich CLI.

## Architecture

```mermaid
flowchart LR
    UI[FastAPI Study UI / Rich CLI] --> Store[SQLite FlashcardStore]
    Store --> SM2[SuperMemo SM-2 Scheduler]
    SM2 -->|Quality 0-2| Reset[Reset Reps=0, Interval=1d]
    SM2 -->|Quality 3-5| Grow[1d -> 6d -> Interval * EF]
```

## Quickstart

```bash
uv sync --dev
uv run sm2 due --deck sql
uv run sm2 review 1 --quality 5
```

## Development

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest -v
```

## License

MIT
