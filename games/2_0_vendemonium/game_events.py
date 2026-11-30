"""Vendemonium's own book events. Rows are +1 when the board has padding (as in the SDK's events)."""

KICK = "kick"
COIN_MULTIPLIER = "coinMultiplier"  # base game: coins multiply the spin's win
COIN_BOX = "coinBox"  # free spins: coins added to the persistent Coin Box, which multiplies the win
SCATTER_WIN = "scatterWin"
POSSESSION = "possession"
STICKY_COINS = "stickyCoins"


def _row(gamestate, row):
    return row + 1 if gamestate.config.include_padding else row


def _cents(gamestate, amount):
    return int(round(min(amount, gamestate.config.wincap) * 100))


def _coin_positions(gamestate, coins):
    return [{"reel": c["reel"], "row": _row(gamestate, c["row"]), "multiplier": c["value"]} for c in coins]


def kick_event(gamestate, symbol: str, positions: list):
    """The machine is kicked: the stuck snacks at these positions drop and all become `symbol`."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": KICK,
            "symbol": symbol,
            "positions": [{"reel": p["reel"], "row": _row(gamestate, p["row"])} for p in positions],
        }
    )


def coin_multiplier_event(gamestate, coins: list, coin_sum: int, base_win: float, total_win: float):
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": COIN_MULTIPLIER,
            "coins": _coin_positions(gamestate, coins),
            "coinSum": coin_sum,
            "baseWin": _cents(gamestate, base_win),
            "totalWin": _cents(gamestate, total_win),
        }
    )


def coin_box_event(gamestate, coins: list, added: int, base_win: float, total_win: float):
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": COIN_BOX,
            "coins": _coin_positions(gamestate, coins),
            "added": added,
            "coinBox": gamestate.coin_box,
            "baseWin": _cents(gamestate, base_win),
            "totalWin": _cents(gamestate, total_win),
        }
    )


def scatter_win_event(gamestate, count: int, amount: float):
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": SCATTER_WIN,
            "count": count,
            "amount": _cents(gamestate, amount),
        }
    )


def possession_event(gamestate, new_coins: int, levels_gained: list, extra_fs: int):
    """Meter progress after a free spin; `levelsGained` lists any levels reached on this spin."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": POSSESSION,
            "newCoins": new_coins,
            "meter": gamestate.possession_coins,
            "level": gamestate.possession_level,
            "levelsGained": levels_gained,
            "extraFs": extra_fs,
            "totalFs": gamestate.tot_fs,
        }
    )


def sticky_coins_event(gamestate):
    """The coins that stay on the grid for the next free spin (Possession level 3+)."""
    gamestate.book.add_event(
        {
            "index": len(gamestate.book.events),
            "type": STICKY_COINS,
            "coins": _coin_positions(gamestate, gamestate.sticky_coins),
        }
    )
