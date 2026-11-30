"""Vendemonium board calculations."""

import random

from src.calculations.statistics import get_random_outcome
from src.executables.executables import Executables

# The Kick: which snack the stuck positions turn into, and how many of it the board then holds
KICK_SYMBOLS = {"L5": 20, "L4": 18, "L3": 16, "L2": 13, "L1": 10, "H4": 9, "H3": 6, "H2": 4, "H1": 2}
KICK_TOTALS = {8: 55, 9: 22, 10: 12, 11: 6, 12: 5}


class GameCalculations(Executables):
    """Coin and Kick helpers."""

    def get_board_coins(self) -> list:
        """All Cursed Coins on the board: [{"reel", "row", "value", "locked"}]."""
        coins = []
        for reel, column in enumerate(self.board):
            for row, sym in enumerate(column):
                if sym.name == "M":
                    coins.append({"reel": reel, "row": row, "value": sym.multiplier, "locked": bool(sym.locked)})
        return coins

    def plan_kick(self):
        """Choose the kick symbol and the board positions that turn into it (a guaranteed 8+ win)."""
        symbol = get_random_outcome(KICK_SYMBOLS)
        target = get_random_outcome(KICK_TOTALS)
        have = 0
        candidates = []
        for reel, column in enumerate(self.board):
            for row, sym in enumerate(column):
                if sym.name == symbol:
                    have += 1
                elif not sym.defn.special:
                    candidates.append({"reel": reel, "row": row})
        need = max(0, target - have)
        if need == 0 or need > len(candidates):
            return symbol, []
        return symbol, random.sample(candidates, need)
