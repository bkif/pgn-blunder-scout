"""Deterministic material + piece-square heuristic evaluator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from pgn_scout.parser import MoveRecord

PIECE_VALUES_CP: Dict[str, int] = {
    "P": 100,
    "N": 320,
    "B": 330,
    "R": 500,
    "Q": 900,
    "K": 0,
}

# Center control bonus (ranks 0..7, files 0..7)
CENTER_BONUS: List[List[int]] = [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [0, 5, 5, 10, 10, 5, 5, 0],
    [0, 5, 15, 20, 20, 15, 5, 0],
    [0, 10, 20, 30, 30, 20, 10, 0],
    [0, 10, 20, 30, 30, 20, 10, 0],
    [0, 5, 15, 20, 20, 15, 5, 0],
    [0, 5, 5, 10, 10, 5, 5, 0],
    [0, 0, 0, 0, 0, 0, 0, 0],
]


@dataclass(frozen=True)
class PlyEvaluation:
    ply: int
    move_number: int
    color: str
    san: str
    eval_cp: int
    swing_cp: int
    classification: str


def evaluate_board_cp(board: Dict[Tuple[int, int], str]) -> int:
    """Return static evaluation in centipawns from White's perspective."""
    score = 0
    for (file_idx, rank_idx), piece in board.items():
        base = PIECE_VALUES_CP.get(piece.upper(), 0)
        pos_bonus = CENTER_BONUS[rank_idx][file_idx] if piece.upper() != "K" else 0
        total = base + pos_bonus
        if piece.isupper():
            score += total
        else:
            score -= total
    return score


def classify_swing(swing_for_mover_cp: int) -> str:
    """Classify a move based on centipawn swing from the mover's perspective."""
    if swing_for_mover_cp <= -250:
        return "Blunder"
    if swing_for_mover_cp <= -120:
        return "Mistake"
    if swing_for_mover_cp <= -50:
        return "Inaccuracy"
    if swing_for_mover_cp >= 150:
        return "Great Move"
    return "Normal"


def evaluate_game(moves: List[MoveRecord], initial_cp: int = 0) -> List[PlyEvaluation]:
    """Evaluate all plies and compute centipawn swings."""
    results: List[PlyEvaluation] = []
    prev_cp = initial_cp

    for move in moves:
        curr_cp = evaluate_board_cp(move.board_after)
        raw_delta = curr_cp - prev_cp
        mover_swing = raw_delta if move.color == "white" else -raw_delta
        results.append(
            PlyEvaluation(
                ply=move.ply,
                move_number=move.move_number,
                color=move.color,
                san=move.san,
                eval_cp=curr_cp,
                swing_cp=mover_swing,
                classification=classify_swing(mover_swing),
            )
        )
        prev_cp = curr_cp

    return results
