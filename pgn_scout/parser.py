"""Pure Python PGN header and SAN movetext parser with board state tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Dict, List, Optional, Tuple

FILES = "abcdefgh"
RANKS = "12345678"
RESULTS = {"1-0", "0-1", "1/2-1/2", "*"}


@dataclass(frozen=True)
class MoveRecord:
    ply: int
    move_number: int
    color: str  # "white" | "black"
    san: str
    board_after: Dict[Tuple[int, int], str]


@dataclass
class ParsedGame:
    headers: Dict[str, str] = field(default_factory=dict)
    moves: List[MoveRecord] = field(default_factory=list)
    result: str = "*"


def initial_board() -> Dict[Tuple[int, int], str]:
    board: Dict[Tuple[int, int], str] = {}
    back_rank = ["R", "N", "B", "Q", "K", "B", "N", "R"]
    for f_idx, piece in enumerate(back_rank):
        board[(f_idx, 0)] = piece
        board[(f_idx, 1)] = "P"
        board[(f_idx, 6)] = "p"
        board[(f_idx, 7)] = piece.lower()
    return board


def _strip_comments_and_variations(movetext: str) -> str:
    # Remove brace comments {...}
    text = re.sub(r"\{[^}]*\}", " ", movetext)
    # Remove semicolon comments to end of line
    text = re.sub(r";[^\n]*", " ", text)
    # Remove nested parenthesized variations (...)
    out: List[str] = []
    depth = 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif depth == 0:
            out.append(ch)
    return "".join(out)


def _is_white_piece(piece: str) -> bool:
    return piece.isupper()


def _can_reach(
    board: Dict[Tuple[int, int], str],
    src: Tuple[int, int],
    dst: Tuple[int, int],
    piece_type: str,
    is_white: bool,
    is_capture: bool,
) -> bool:
    sf, sr = src
    df, dr = dst
    dx = df - sf
    dy = dr - sr
    adx = abs(dx)
    ady = abs(dy)

    if piece_type == "P":
        direction = 1 if is_white else -1
        start_rank = 1 if is_white else 6
        if is_capture:
            return adx == 1 and dy == direction
        if dx != 0:
            return False
        if dy == direction:
            return dst not in board
        if dy == 2 * direction and sr == start_rank:
            mid = (sf, sr + direction)
            return mid not in board and dst not in board
        return False

    if piece_type == "N":
        return (adx, ady) in {(1, 2), (2, 1)}

    if piece_type == "K":
        return adx <= 1 and ady <= 1 and (adx + ady > 0)

    if piece_type == "B":
        if adx != ady or adx == 0:
            return False
    elif piece_type == "R":
        if (dx != 0 and dy != 0) or (dx == 0 and dy == 0):
            return False
    elif piece_type == "Q":
        if not ((adx == ady and adx > 0) or ((dx == 0) != (dy == 0))):
            return False
    else:
        return False

    step_f = 0 if dx == 0 else (1 if dx > 0 else -1)
    step_r = 0 if dy == 0 else (1 if dy > 0 else -1)
    cf, cr = sf + step_f, sr + step_r
    while (cf, cr) != dst:
        if (cf, cr) in board:
            return False
        cf += step_f
        cr += step_r
    return True


def _apply_san(
    board: Dict[Tuple[int, int], str], san: str, is_white: bool
) -> Dict[Tuple[int, int], str]:
    next_board = dict(board)
    clean = san.rstrip("+#!?")

    if clean in {"O-O", "0-0"}:
        rank = 0 if is_white else 7
        king = "K" if is_white else "k"
        rook = "R" if is_white else "r"
        next_board.pop((4, rank), None)
        next_board.pop((7, rank), None)
        next_board[(6, rank)] = king
        next_board[(5, rank)] = rook
        return next_board

    if clean in {"O-O-O", "0-0-0"}:
        rank = 0 if is_white else 7
        king = "K" if is_white else "k"
        rook = "R" if is_white else "r"
        next_board.pop((4, rank), None)
        next_board.pop((0, rank), None)
        next_board[(2, rank)] = king
        next_board[(3, rank)] = rook
        return next_board

    promo: Optional[str] = None
    if "=" in clean:
        clean, promo = clean.split("=", 1)

    is_capture = "x" in clean
    clean_no_cap = clean.replace("x", "")

    if len(clean_no_cap) < 2:
        raise ValueError(f"Invalid SAN move: {san}")

    dst_file = FILES.index(clean_no_cap[-2])
    dst_rank = RANKS.index(clean_no_cap[-1])
    dst = (dst_file, dst_rank)

    prefix = clean_no_cap[:-2]
    if prefix and prefix[0] in "KQRBN":
        piece_type = prefix[0]
        disambig = prefix[1:]
    else:
        piece_type = "P"
        disambig = prefix

    target_piece = piece_type if is_white else piece_type.lower()
    candidates: List[Tuple[int, int]] = []

    for sq, piece in next_board.items():
        if piece != target_piece:
            continue
        if disambig:
            f_char = FILES[sq[0]]
            r_char = RANKS[sq[1]]
            if len(disambig) == 1:
                if disambig in FILES and f_char != disambig:
                    continue
                if disambig in RANKS and r_char != disambig:
                    continue
            elif len(disambig) == 2:
                if f_char != disambig[0] or r_char != disambig[1]:
                    continue
        if _can_reach(next_board, sq, dst, piece_type, is_white, is_capture):
            candidates.append(sq)

    if not candidates:
        raise ValueError(f"Could not resolve SAN move '{san}' on current board")

    src = candidates[0]
    moved_piece = next_board.pop(src)

    # En passant capture
    if piece_type == "P" and is_capture and dst not in next_board:
        ep_sq = (dst[0], src[1])
        next_board.pop(ep_sq, None)

    if promo:
        moved_piece = promo.upper() if is_white else promo.lower()

    next_board[dst] = moved_piece
    return next_board


def parse_pgn(pgn_text: str) -> ParsedGame:
    headers: Dict[str, str] = {}
    body_lines: List[str] = []

    for line in pgn_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        header_match = re.match(r'^\[(\w+)\s+"(.*)"\]$', stripped)
        if header_match:
            headers[header_match.group(1)] = header_match.group(2)
        else:
            body_lines.append(stripped)

    movetext = _strip_comments_and_variations(" ".join(body_lines))
    tokens = movetext.split()

    board = initial_board()
    moves: List[MoveRecord] = []
    result = "*"
    ply = 0

    for token in tokens:
        if token in RESULTS:
            result = token
            break
        if re.match(r"^\d+\.+$", token) or token.startswith("$"):
            continue
        # Strip inline move number prefix like "1.e4" or "12...Nf6"
        san = re.sub(r"^\d+\.+", "", token)
        if not san:
            continue

        is_white = ply % 2 == 0
        board = _apply_san(board, san, is_white)
        ply += 1
        moves.append(
            MoveRecord(
                ply=ply,
                move_number=(ply + 1) // 2,
                color="white" if is_white else "black",
                san=san,
                board_after=board,
            )
        )

    return ParsedGame(headers=headers, moves=moves, result=result)
