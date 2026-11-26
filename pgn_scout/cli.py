"""CLI entry point for PGN Blunder Scout."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from typing import List, Optional

from rich.console import Console
from rich.table import Table

from pgn_scout.evaluator import PlyEvaluation, evaluate_game
from pgn_scout.parser import parse_pgn

DEMO_PGN = """[Event "Casual Demo Game"]
[Site "Local"]
[White "Player A"]
[Black "Player B"]
[Result "1-0"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. c3 Nf6 5. d4 exd4 6. cxd4 Bb4+
7. Bd2 Bxd2+ 8. Nbxd2 d5 9. exd5 Nxd5 10. Qb3 Na5 11. Qa4+ c6
12. Bxd5 Qxd5 13. O-O O-O 14. Rfe1 b6 15. Re5 Qd6 16. Ne4 Qc7
17. Qc2 f6 18. Rh5 g6 19. Rh4 Bf5 20. Nfd2 Rae8 21. f3 Nb7 22. Qxc6 1-0
"""


def _render_table(evals: List[PlyEvaluation], title: str) -> None:
    console = Console()
    table = Table(title=title, show_lines=False)
    table.add_column("#", justify="right", style="dim")
    table.add_column("Color", style="cyan")
    table.add_column("Move", style="bold")
    table.add_column("Eval (cp)", justify="right")
    table.add_column("Swing (cp)", justify="right")
    table.add_column("Class", style="magenta")

    for item in evals:
        if item.classification == "Normal":
            continue
        table.add_row(
            str(item.move_number),
            item.color,
            item.san,
            f"{item.eval_cp:+d}",
            f"{item.swing_cp:+d}",
            item.classification,
        )

    if table.row_count == 0:
        for item in evals[-6:]:
            table.add_row(
                str(item.move_number),
                item.color,
                item.san,
                f"{item.eval_cp:+d}",
                f"{item.swing_cp:+d}",
                item.classification,
            )

    console.print(table)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pgn-scout",
        description="Analyze a PGN file for tactical swings and blunders.",
    )
    parser.add_argument("pgn_file", nargs="?", help="Path to a .pgn file")
    parser.add_argument(
        "--demo", action="store_true", help="Run analysis on a built-in demo game"
    )
    parser.add_argument(
        "--json", action="store_true", dest="as_json", help="Output results as JSON"
    )
    args = parser.parse_args(argv)

    if not args.demo and not args.pgn_file:
        parser.error("Provide a PGN file path or pass --demo.")

    if args.demo:
        pgn_text = DEMO_PGN
    else:
        path = Path(args.pgn_file)
        if not path.is_file():
            print(f"Error: file not found: {path}", file=sys.stderr)
            return 1
        pgn_text = path.read_text(encoding="utf-8")

    game = parse_pgn(pgn_text)
    evals = evaluate_game(game.moves)

    if args.as_json:
        payload = {
            "headers": game.headers,
            "result": game.result,
            "evaluations": [asdict(e) for e in evals],
        }
        print(json.dumps(payload, indent=2))
    else:
        white = game.headers.get("White", "White")
        black = game.headers.get("Black", "Black")
        _render_table(evals, title=f"PGN Blunder Scout: {white} vs {black} ({game.result})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
