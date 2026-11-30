"""Optimizer targets for Vendemonium (RTP 96.5% in every mode, 20,000x cap).

Condition rtp is per unit of mode cost. For a fence: P(hit) = 1/hr and average win = hr * rtp * cost (x bet).

Organic free spins keep their natural ~140x average (the raw books' mean). Aiming them at the buy's 96.5x
made the optimizer drop nearly every big organic bonus (1000x+ fell to 1 in 2.3M spins). Targets:
    base  (1x):     free spins 1 in 400 (~140x), base win 1 in 3.5, max win 1 in 5M
    extra_coin (1.25x):  free spins 1 in 200 (~140x), base win 1 in 3.5, max win 1 in 5M
    bonus (100x):   max win 1 in 50k
    super (400x):   max win 1 in 25k
"""

from optimization_program.optimization_config import (
    ConstructScaling,
    ConstructParameters,
    ConstructFenceBias,
    ConstructConditions,
    verify_optimization_input,
)

RTP = 0.965


def wincap_rtp(one_in: float, cap: float, cost: float) -> float:
    return cap / (one_in * cost)


def params(test_spins, test_weights):
    return ConstructParameters(
        num_show=5000,
        num_per_fence=10000,
        min_m2m=4,
        max_m2m=8,
        pmb_rtp=1.0,
        sim_trials=5000,
        test_spins=test_spins,
        test_weights=test_weights,
        score_type="rtp",
    ).return_dict()


class OptimizationSetup:
    def __init__(self, game_config):
        self.game_config = game_config
        cap = game_config.wincap

        def spin_mode(cost, fs_one_in, fs_avg, test_spins):
            wc = wincap_rtp(5e6, cap, cost)
            fs = fs_avg / (fs_one_in * cost)
            return {
                "conditions": {
                    "wincap": ConstructConditions(rtp=wc, av_win=cap, search_conditions=cap).return_dict(),
                    "0": ConstructConditions(rtp=0, av_win=0, search_conditions=0).return_dict(),
                    "freegame": ConstructConditions(
                        rtp=fs, hr=fs_one_in, search_conditions={"symbol": "scatter"}
                    ).return_dict(),
                    "basegame": ConstructConditions(hr=3.5, rtp=RTP - wc - fs).return_dict(),
                },
                "scaling": ConstructScaling(
                    [
                        {"criteria": "basegame", "scale_factor": 1.2, "win_range": (1, 2), "probability": 1.0},
                        {"criteria": "basegame", "scale_factor": 3.0, "win_range": (2, 5), "probability": 1.0},
                        {"criteria": "basegame", "scale_factor": 2.0, "win_range": (5, 10), "probability": 1.0},
                        {"criteria": "basegame", "scale_factor": 0.7, "win_range": (10, 20), "probability": 1.0},
                        {"criteria": "freegame", "scale_factor": 0.8, "win_range": (1000, 3000), "probability": 1.0},
                        {"criteria": "freegame", "scale_factor": 1.2, "win_range": (5000, 10000), "probability": 1.0},
                    ]
                ).return_dict(),
                "parameters": params(test_spins, [0.3, 0.4, 0.3]),
                "distribution_bias": ConstructFenceBias(
                    applied_criteria=["basegame"],
                    bias_ranges=[(0.5, 1.5)],
                    bias_weights=[0.2],
                ).return_dict(),
            }

        def buy_mode(cost, wincap_one_in, avg):
            wc = wincap_rtp(wincap_one_in, cap, cost)
            return {
                "conditions": {
                    "wincap": ConstructConditions(rtp=wc, av_win=cap, search_conditions=cap).return_dict(),
                    "freegame": ConstructConditions(rtp=RTP - wc, hr="x").return_dict(),
                },
                "scaling": ConstructScaling(
                    [
                        {"criteria": "freegame", "scale_factor": 0.9, "win_range": (avg * 0.2, avg * 0.5),
                         "probability": 1.0},
                        {"criteria": "freegame", "scale_factor": 0.8, "win_range": (avg * 10, avg * 20),
                         "probability": 1.0},
                        {"criteria": "freegame", "scale_factor": 1.2, "win_range": (avg * 30, avg * 60),
                         "probability": 1.0},
                    ]
                ).return_dict(),
                "parameters": params([10, 20, 50], [0.6, 0.2, 0.2]),
            }

        self.game_config.opt_params = {
            "base": spin_mode(1.0, 400, 140, [50, 100, 200]),
            "extra_coin": spin_mode(1.25, 200, 140, [40, 80, 160]),
            "after_hours": buy_mode(100, 5e4, 96.5),
            "possessed_start": buy_mode(400, 2.5e4, 386),
        }

        verify_optimization_input(self.game_config, self.game_config.opt_params)
