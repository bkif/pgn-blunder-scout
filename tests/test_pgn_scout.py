"""Tests for PGN Blunder Scout."""

from __future__ import annotations

import json
from pathlib import Path

from pgn_scout.cli import main
from pgn_scout.evaluator import classify_swing, evaluate_game
from pgn_scout.parser import parse_pgn


def test_parse_pgn_strips_comments_and_variations() -> None:
    pgn = """
    [Event "Test"]
    [White "Alice"]
    [Black "Bob"]

    1. e4 {best by test} e5 (1... c5 2. Nf3) 2. Nf3 Nc6 1-0
    """
    game = parse_pgn(pgn)
    assert game.headers["White"] == "Alice"
    assert game.result == "1-0"
    assert [m.san for m in game.moves] == ["e4", "e5", "Nf3", "Nc6"]


def test_material_swing_detects_blunder() -> None:
    pgn = "1. e4 e5 2. Qh5 Nc6 3. Qxf7#"
    game = parse_pgn(pgn)
    evals = evaluate_game(game.moves)
    assert len(evals) == 5
    # Qxf7# captures a pawn (+100cp)
    assert evals[-1].swing_cp >= 100
    assert classify_swing(-300) == "Blunder"
    assert classify_swing(-150) == "Mistake"
    assert classify_swing(-60) == "Inaccuracy"
    assert classify_swing(200) == "Great Move"


def test_cli_demo_and_json_output(capsys) -> None:
    code = main(["--demo", "--json"])
    assert code == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["result"] == "1-0"
    assert len(data["evaluations"]) > 0


def test_cli_missing_file_returns_nonzero(tmp_path: Path) -> None:
    missing = tmp_path / "nope.pgn"
    code = main([str(missing)])
    assert code == 1
