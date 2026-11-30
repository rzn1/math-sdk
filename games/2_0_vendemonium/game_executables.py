"""Vendemonium's game actions: tumbles, The Kick, coins, Coin Box, Possession Meter, sticky coins."""

import random

from game_calculations import GameCalculations
from game_events import (
    kick_event,
    coin_multiplier_event,
    coin_box_event,
    scatter_win_event,
    possession_event,
    sticky_coins_event,
)
from src.calculations.scatter import Scatter
from src.events.events import (
    reveal_event,
    set_win_event,
    set_total_event,
    fs_trigger_event,
    update_freespin_event,
)


class GameExecutables(GameCalculations):

    # ---- wins and tumbles -------------------------------------------------------------------------

    def get_scatterpays_update_wins(self):
        """Evaluate pay-anywhere wins (marks winners to explode) and add them to the spin."""
        self.win_data = Scatter.get_scatterpay_wins(self.config, self.board, global_multiplier=1)
        Scatter.record_scatter_wins(self)
        self.win_manager.tumble_win = self.win_data["totalWin"]
        self.win_manager.update_spinwin(self.win_data["totalWin"])

    def tumble_until_settled(self):
        """Pay the board, then tumble and pay again until nothing wins."""
        self.get_scatterpays_update_wins()
        self.emit_tumble_win_events()
        while self.win_data["totalWin"] > 0 and not self.wincap_triggered:
            self.tumble_game_board()
            self.get_scatterpays_update_wins()
            self.emit_tumble_win_events()

    # ---- The Kick (base game) ---------------------------------------------------------------------

    def maybe_kick(self) -> bool:
        """On a dead spin, sometimes the machine is kicked and the stuck snacks drop as one symbol."""
        chance = self.get_current_distribution_conditions().get("kick_chance", 0.0)
        if self.win_manager.spin_win > 0 or chance <= 0 or random.random() >= chance:
            return False
        symbol, positions = self.plan_kick()
        if not positions:
            return False
        for p in positions:
            self.board[p["reel"]][p["row"]] = self.create_symbol(symbol)
        self.get_special_symbols_on_board()
        kick_event(self, symbol, positions)
        self.record({"kick": symbol, "gametype": self.gametype})
        return True

    # ---- end of a spin ----------------------------------------------------------------------------

    def finish_base_spin(self):
        """Coins on the board multiply the spin's win; clocks pay when they trigger free spins."""
        base_win = self.win_manager.spin_win
        coins = self.get_board_coins()
        coin_sum = sum(c["value"] for c in coins)
        if base_win > 0 and coin_sum > 0:
            self.win_manager.set_spin_win(base_win * coin_sum)
            coin_multiplier_event(self, coins, coin_sum, base_win, self.win_manager.spin_win)
            self.evaluate_wincap()

        clocks = self.count_special_symbols("scatter")
        if clocks >= min(self.config.scatter_pays):
            pay = self.config.scatter_pays[min(clocks, max(self.config.scatter_pays))]
            self.win_manager.update_spinwin(pay)
            scatter_win_event(self, clocks, pay)
            self.evaluate_wincap()

        if self.win_manager.spin_win > 0:
            set_win_event(self)
        set_total_event(self)

    def finish_free_spin(self):
        """Coins feed the Coin Box on a winning spin, and every new coin fills the Possession Meter."""
        base_win = self.win_manager.spin_win
        coins = self.get_board_coins()
        if base_win > 0:
            added = sum(c["value"] for c in coins)
            self.coin_box += added
            if self.coin_box > 0:
                self.win_manager.set_spin_win(base_win * self.coin_box)
                coin_box_event(self, coins, added, base_win, self.win_manager.spin_win)
                self.evaluate_wincap()
        if self.win_manager.spin_win > 0:
            set_win_event(self)
        set_total_event(self)
        return coins

    def update_possession(self, coins: list):
        """Count the coins that landed this spin and apply any Possession levels reached."""
        new_coins = [c for c in coins if not c["locked"]]
        self.possession_coins += len(new_coins)
        gained = []
        thresholds = self.config.possession_thresholds
        while self.possession_level < len(thresholds) and self.possession_coins >= thresholds[self.possession_level]:
            self.possession_level += 1
            gained.append(self.possession_level)
        extra = self.config.possession_extra_fs * len(gained)
        self.tot_fs += extra

        if self.possession_level >= 3:
            self.update_sticky_coins(coins)
            if 4 in gained:  # DEMONIC: every sticky coin doubles once more
                for c in self.sticky_coins:
                    c["value"] *= 2
        if new_coins or gained:
            possession_event(self, len(new_coins), gained, extra)
        if self.possession_level >= 3 and self.sticky_coins:
            sticky_coins_event(self)

    def update_sticky_coins(self, coins: list):
        """From level 3 the coins stay on their coil. Existing sticky coins keep their place first."""
        held = [c for c in coins if c["locked"]]
        fresh = sorted((c for c in coins if not c["locked"]), key=lambda c: -c["value"])
        keep = (held + fresh)[: self.config.sticky_coin_cap]
        self.sticky_coins = [{"reel": c["reel"], "row": c["row"], "value": c["value"]} for c in keep]

    # ---- free spins -------------------------------------------------------------------------------

    def update_freespin(self) -> None:
        self.fs += 1
        update_freespin_event(self)
        self.global_multiplier = 1
        self.win_manager.reset_spin_win()
        self.win_data = {}

    def draw_free_board(self):
        """Draw the free-spin board, put the sticky coins back on their coils, then reveal it."""
        self.draw_board(emit_event=False)
        for c in self.sticky_coins:
            sym = self.create_symbol("M")
            sym.assign_attribute({"multiplier": c["value"], "locked": True})
            self.board[c["reel"]][c["row"]] = sym
        if self.sticky_coins:
            self.get_special_symbols_on_board()
        reveal_event(self)

    def update_freespin_amount(self, scatter_key: str = "scatter"):
        self.tot_fs = self.config.freespin_triggers[self.gametype][self.count_special_symbols(scatter_key)]
        fs_trigger_event(self, basegame_trigger=self.gametype == self.config.basegame_type,
                         freegame_trigger=self.gametype != self.config.basegame_type)
