# PGN Blunder Scout

Chess PGN tactical swing and blunder CLI powered by a deterministic material + piece-square heuristic evaluator.

## Features
- **Pure Python PGN Parser:** Parses headers, strips comments `{...}` and variations `(...)`, and tracks move-by-move board state.
- **Deterministic Heuristic Evaluator:** Computes centipawn-equivalent material and piece-square balance per ply and classifies turning points (`Blunder`, `Mistake`, `Inaccuracy`, `Great Move`).
- **Rich Terminal Output & JSON Export:** Displays a formatted `rich` summary table or exports structured JSON with `--json`.

## Setup & Usage

```bash
pip install -e ".[dev]"
python -m pgn_scout.cli --demo
python -m pgn_scout.cli path/to/game.pgn --json
```

## Testing

```bash
python -m pytest -v
```
