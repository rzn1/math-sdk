import os
from src.config.config import Config
from src.config.distributions import Distribution
from src.config.betmode import BetMode


class GameConfig(Config):
    """Vendemonium: 6x5 pay-anywhere tumbler in a possessed vending machine.

    Symbols: H1 Cursed Cola, H2 Ghost Chips, H3 Zombie Gummy Worms, H4 Choco-Demon,
             L1 Mint, L2 Gum, L3 Jawbreaker, L4 Toffee, L5 Lollipop,
             S 3 AM Clock (scatter), M Cursed Coin (multiplier). W exists only because the SDK's
             scatter-pay evaluator expects a wild key; it is never on the reels.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        super().__init__()
        self.game_id = "2_0_vendemonium"
        self.game_name = "vendemonium"
        self.provider_numer = 0
        self.working_name = "Vendemonium"
        self.wincap = 20000.0
        self.win_type = "scatter"
        self.rtp = 0.965
        self.construct_paths()

        self.num_reels = 6
        self.num_rows = [5] * self.num_reels

        # pay anywhere: 8-9, 10-11, 12+ of a kind
        t1, t2, t3 = (8, 9), (10, 11), (12, 30)
        pays = {
            "H1": (10, 25, 50),
            "H2": (2.5, 10, 25),
            "H3": (2, 5, 15),
            "H4": (1.5, 2, 12),
            "L1": (1, 1.5, 10),
            "L2": (0.8, 1.2, 8),
            "L3": (0.5, 1, 5),
            "L4": (0.4, 0.9, 4),
            "L5": (0.2, 0.7, 2),  # Stake needs payouts in 0.1x steps
        }
        pay_group = {}
        for sym, (a, b, c) in pays.items():
            pay_group[(t1, sym)] = a
            pay_group[(t2, sym)] = b
            pay_group[(t3, sym)] = c
        self.paytable = self.convert_range_table(pay_group)

        self.include_padding = True
        self.special_symbols = {"wild": ["W"], "scatter": ["S"], "multiplier": ["M"]}

        # 4+ clocks: 10 free spins; 3+ clocks during the bonus: +5
        self.freespin_triggers = {
            self.basegame_type: {n: 10 for n in range(4, 31)},
            self.freegame_type: {n: 5 for n in range(3, 31)},
        }
        self.anticipation_triggers = {
            self.basegame_type: min(self.freespin_triggers[self.basegame_type].keys()) - 1,
            self.freegame_type: min(self.freespin_triggers[self.freegame_type].keys()) - 1,
        }
        # clocks pay on the triggering base spin (x bet); 6 or more pay the top amount
        self.scatter_pays = {4: 3, 5: 5, 6: 100}

        # Possession Meter: coins needed for levels 1-4, and free spins added per level
        self.possession_thresholds = [4, 8, 11, 15]
        self.possession_extra_fs = 3
        self.sticky_coin_cap = 8
        self.copper_max = 3  # level 1+ removes coins worth this or less (x2, x3)
        self.soul_coin = 1000  # level 4 only

        reels = {"BR0": "BR0.csv", "FR0": "FR0.csv", "WCAP": "WCAP.csv"}
        self.reels = {}
        for r, f in reels.items():
            self.reels[r] = self.read_reels_csv(os.path.join(self.reels_path, f))

        self.padding_reels[self.basegame_type] = self.reels["BR0"]
        self.padding_reels[self.freegame_type] = self.reels["FR0"]

        # Cursed Coin values (value: weight). copper 2-10, silver 12-50, gold 75-250, green 500
        base_coins = {2: 400, 3: 250, 4: 160, 5: 110, 8: 60, 10: 45, 12: 22, 15: 15, 20: 10, 25: 6, 50: 3,
                      75: 1.2, 100: 0.8, 250: 0.2, 500: 0.05}
        free_coins = {2: 400, 3: 250, 4: 160, 5: 110, 8: 50, 10: 35, 12: 18, 15: 13, 20: 9, 25: 6, 50: 3,
                      75: 1.2, 100: 0.8, 250: 0.25, 500: 0.08}
        soul_weight = 0.06  # relative to free_coins, added at level 4
        wcap_coins = {25: 10, 50: 10, 75: 8, 100: 8, 250: 4, 500: 2}

        self.soul_weight = soul_weight
        maxwin = self.wincap

        def wincap_dist(scatter_triggers, start_level=0):
            return Distribution(
                criteria="wincap",
                quota=0.001,
                win_criteria=maxwin,
                conditions={
                    "reel_weights": {
                        self.basegame_type: {"BR0": 1},
                        self.freegame_type: {"FR0": 1, "WCAP": 4},
                    },
                    "mult_values": {self.basegame_type: base_coins, self.freegame_type: wcap_coins},
                    "scatter_triggers": scatter_triggers,
                    "kick_chance": 0.0,
                    "start_level": start_level,
                    "force_wincap": True,
                    "force_freegame": True,
                },
            )

        def freegame_dist(quota, scatter_triggers, start_level=0):
            return Distribution(
                criteria="freegame",
                quota=quota,
                conditions={
                    "reel_weights": {self.basegame_type: {"BR0": 1}, self.freegame_type: {"FR0": 1}},
                    "mult_values": {self.basegame_type: base_coins, self.freegame_type: free_coins},
                    "scatter_triggers": scatter_triggers,
                    "kick_chance": 0.0,
                    "start_level": start_level,
                    "force_wincap": False,
                    "force_freegame": True,
                },
            )

        def zero_dist(quota):
            return Distribution(
                criteria="0",
                quota=quota,
                win_criteria=0.0,
                conditions={
                    "reel_weights": {self.basegame_type: {"BR0": 1}},
                    "mult_values": {self.basegame_type: base_coins, self.freegame_type: free_coins},
                    "kick_chance": 0.0,
                    "force_wincap": False,
                    "force_freegame": False,
                },
            )

        def basegame_dist(quota):
            return Distribution(
                criteria="basegame",
                quota=quota,
                conditions={
                    "reel_weights": {self.basegame_type: {"BR0": 1}},
                    "mult_values": {self.basegame_type: base_coins, self.freegame_type: free_coins},
                    # The Kick: chance per dead spin (no win on the reveal) that the machine gets kicked
                    "kick_chance": 0.013,
                    "force_wincap": False,
                    "force_freegame": False,
                },
            )

        organic_triggers = {4: 50, 5: 8, 6: 1}
        buy_triggers = {4: 50, 5: 8, 6: 1}

        self.bet_modes = [
            BetMode(
                name="base",
                cost=1.0,
                rtp=self.rtp,
                max_win=maxwin,
                auto_close_disabled=False,
                is_feature=True,
                is_buybonus=False,
                distributions=[
                    wincap_dist({5: 1}),
                    freegame_dist(0.1, organic_triggers),
                    zero_dist(0.4),
                    basegame_dist(0.5),
                ],
            ),
            # EXTRA COIN (extra_coin): 1.25x the bet, free spins twice as often. Same game; only the quotas and
            # optimisation targets differ.
            BetMode(
                name="extra_coin",
                cost=1.25,
                rtp=self.rtp,
                max_win=maxwin,
                auto_close_disabled=False,
                is_feature=True,
                is_buybonus=False,
                distributions=[
                    wincap_dist({5: 1}),
                    freegame_dist(0.2, organic_triggers),
                    zero_dist(0.3),
                    basegame_dist(0.5),
                ],
            ),
            # Buy After Hours (100x)
            BetMode(
                name="after_hours",
                cost=100,
                rtp=self.rtp,
                max_win=maxwin,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    wincap_dist({4: 1}),
                    freegame_dist(0.999, buy_triggers),
                ],
            ),
            # Buy Possessed Start (400x): free spins begin at Possession level 3 (POSSESSED)
            BetMode(
                name="possessed_start",
                cost=400,
                rtp=self.rtp,
                max_win=maxwin,
                auto_close_disabled=False,
                is_feature=False,
                is_buybonus=True,
                distributions=[
                    wincap_dist({4: 1}, start_level=3),
                    freegame_dist(0.999, buy_triggers, start_level=3),
                ],
            ),
        ]
