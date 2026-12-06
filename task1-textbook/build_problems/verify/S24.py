"""S24 tic-tac-toe with planning soft-max players, solved from the fact list by recursion over boards in floating
point (choices use exp); independent of the WebPPL program."""
import json, math
from fractions import Fraction
from functools import lru_cache

LINES = [[(r, c) for c in range(3)] for r in range(3)] + [[(r, c) for r in range(3)] for c in range(3)] + \
        [[(i, i) for i in range(3)], [(i, 2 - i) for i in range(3)]]


def won(board, p):
    return any(all(board[r * 3 + c] == p for r, c in line) for line in LINES)


SIZE = {}  # hand-computation count for answers.py: decision situations and their action cells


def solve(params):
    SIZE.update(normalizations=0, cells=0)
    win = params["win"]
    start = ("o", "?", "?", "?", "?", "x", "?", "?", "?")

    def utility(board, p):
        other = "x" if p == "o" else "o"
        return win if won(board, p) else (-win if won(board, other) else 0)

    def terminal(board):
        return won(board, "x") or won(board, "o") or "?" not in board

    @lru_cache(maxsize=None)
    def policy(board, p):
        SIZE['normalizations'] += 1
        SIZE['cells'] += board.count('?')
        moves = [i for i in range(9) if board[i] == "?"]
        eus = [eu(board, p, i) for i in moves]
        m = max(eus)
        w = [math.exp(e - m) for e in eus]
        z = sum(w)
        return tuple((i, x / z) for i, x in zip(moves, w))

    @lru_cache(maxsize=None)
    def final_utilities(board, p):
        """{final board: probability} when it is p's turn at board and both play by the policy."""
        out = {}
        for i, q in policy(board, p):
            nb = board[:i] + (p,) + board[i + 1:]
            if terminal(nb):
                out[nb] = out.get(nb, 0) + q
            else:
                for fb, r in final_utilities(nb, "x" if p == "o" else "o").items():
                    out[fb] = out.get(fb, 0) + q * r
        return out

    @lru_cache(maxsize=None)
    def eu(board, p, i):
        nb = board[:i] + (p,) + board[i + 1:]
        if terminal(nb):
            return utility(nb, p)
        return sum(r * utility(fb, p) for fb, r in final_utilities(nb, "x" if p == "o" else "o").items())

    return {json.dumps({"x": i // 3, "y": i % 3}, sort_keys=True): Fraction(q) for i, q in policy(start, "o")}
