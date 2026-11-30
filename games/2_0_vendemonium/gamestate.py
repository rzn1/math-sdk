from game_override import GameStateOverride


class GameState(GameStateOverride):
    """One Vendemonium round: a base spin and, if 4+ clocks land, the After Hours free spins."""

    def run_spin(self, sim: int, simulation_seed=None):
        self.reset_seed(sim)
        self.repeat = True
        while self.repeat:
            self.reset_book()
            self.draw_board()

            self.tumble_until_settled()
            if not self.wincap_triggered and self.maybe_kick():
                self.tumble_until_settled()

            self.finish_base_spin()
            self.win_manager.update_gametype_wins(self.gametype)

            if self.check_fs_condition() and self.check_freespin_entry():
                self.run_freespin_from_base()

            self.evaluate_finalwin()
            self.check_repeat()

        self.imprint_wins()

    def run_freespin(self):
        self.reset_fs_spin()
        self.reset_feature_state(self.get_current_distribution_conditions().get("start_level", 0))
        while self.fs < self.tot_fs and not self.wincap_triggered:
            self.update_freespin()
            self.draw_free_board()

            self.tumble_until_settled()

            coins = self.finish_free_spin()
            self.win_manager.update_gametype_wins(self.gametype)

            if self.check_fs_condition():
                self.update_fs_retrigger_amt()
            self.update_possession(coins)

        self.record({"possession": self.possession_level, "gametype": self.gametype})
        self.end_freespin()
