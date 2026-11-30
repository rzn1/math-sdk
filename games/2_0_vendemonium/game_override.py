from game_executables import *
from src.calculations.statistics import get_random_outcome


class GameStateOverride(GameExecutables):
    """Extends the SDK's universal state with Vendemonium's per-round values."""

    def reset_book(self):
        super().reset_book()
        self.tumble_win = 0
        self.reset_feature_state(start_level=0)

    def reset_fs_spin(self):
        super().reset_fs_spin()
        self.global_multiplier = 1

    def reset_feature_state(self, start_level: int) -> None:
        """Free-spins state: Coin Box total, Possession Meter and the sticky coins."""
        self.coin_box = 0
        # a bought head start fills the meter up to that level's threshold
        self.possession_coins = self.config.possession_thresholds[start_level - 1] if start_level > 0 else 0
        self.possession_level = start_level
        self.sticky_coins = []  # [{"reel", "row", "value"}]

    def assign_special_sym_function(self):
        self.special_symbol_functions = {"M": [self.assign_mult_property]}

    def coin_table(self) -> dict:
        """Coin values that can land right now (depends on the Possession level in free spins)."""
        table = self.get_current_distribution_conditions()["mult_values"][self.gametype]
        if self.gametype != self.config.freegame_type:
            return table
        level = self.possession_level
        if level >= 1:
            table = {v: w for v, w in table.items() if v > self.config.copper_max} or table
        if level >= 4:
            table = {**table, self.config.soul_coin: self.config.soul_weight}
        return table

    def assign_mult_property(self, symbol):
        """Give a Cursed Coin its value as it is created (reveal, padding or tumble)."""
        value = get_random_outcome(self.coin_table())
        if self.gametype == self.config.freegame_type and self.possession_level >= 2:
            value *= 2  # GLITCH: coins land doubled
        symbol.assign_attribute({"multiplier": value, "locked": False})

    def check_game_repeat(self):
        if self.repeat == False:
            win_criteria = self.get_current_betmode_distributions().get_win_criteria()
            if win_criteria is not None and self.final_win != win_criteria:
                self.repeat = True
