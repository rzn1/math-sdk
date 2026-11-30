APPLY_TUMBLE_MULTIPLIER = "applyMultiplierToTumble"
UPDATE_GRID = "updateGrid"


def _clone(obj: object):
    t = type(obj)
    if t == dict:
        return {k: _clone(v) for k, v in obj.items()}
    elif t == list:
        return [_clone(x) for x in obj]
    return obj


def update_grid_mult_event(gamestate):
    """Pass updated position multipliers after a win."""
    event = {
        "index": len(gamestate.book.events),
        "type": UPDATE_GRID,
        "gridMultipliers": _clone(gamestate.position_multipliers),
    }
    gamestate.book.add_event(event)


TRANSMUTE = "transmute"


def transmute_event(gamestate, catalysts: list) -> None:
    """Catalysts spreading their dominant neighbour symbol.

    `catalysts` is an ordered list. The frontend must play them in order, because a later
    catalyst can feed on symbols converted by an earlier one. Each entry:
      {"reel", "row", "symbol": <symbol the catalyst became>,
       "converted": [{"reel", "row", "from", "to"}, ...]}
    """
    # Same convention as the other events: rows are shifted by one when the board has top padding.
    off = 1 if gamestate.config.include_padding else 0
    shifted = [
        {
            "reel": c["reel"],
            "row": c["row"] + off,
            "symbol": c["symbol"],
            "converted": [
                {"reel": x["reel"], "row": x["row"] + off, "from": x["from"], "to": x["to"]}
                for x in c["converted"]
            ],
        }
        for c in catalysts
    ]
    event = {
        "index": len(gamestate.book.events),
        "type": TRANSMUTE,
        "radius": gamestate.catalyst_radius(),
        "catalysts": shifted,
    }
    gamestate.book.add_event(event)
