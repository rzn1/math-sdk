"""Full pipeline for Vendemonium: simulate, weight, analyse, check formats. Run from this folder.

    python run.py [sims|opt|all|rustopt]

sims:    books only (100k per mode, ~2.5 min on 14 threads).
opt:     weight the books with game_weights.py (smooth tilt, exact targets), then configs, stat sheet and the
         RGS format/risk checks.
all:     sims then opt (default).
rustopt: use the SDK's Rust optimizer (game_optimization.py) instead of game_weights.py. It cuts the tails of
         this game's distribution badly, so it is kept only for comparison. Needs cargo + MinGW gcc on PATH and
         RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu on this PC.
"""
import os
import sys

sys.path.insert(0, "../..")
from src.config.paths import PROJECT_PATH
from gamestate import GameState
from game_config import GameConfig
from game_weights import apply_weights
from game_optimization import OptimizationSetup
from utils.game_analytics.run_analysis import create_stat_sheet
from utils.rgs_verification import execute_all_tests
from src.state.run_sims import create_books
from src.write_data.write_configs import generate_configs

if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    num_threads = 14
    rust_threads = 14
    batching_size = 8000
    compression = True
    profiling = False

    num_sim_args = {
        "base": int(1e5),
        "extra_coin": int(1e5),
        "after_hours": int(1e5),
        "possessed_start": int(1e5),
    }
    target_modes = list(num_sim_args.keys())

    config = GameConfig()
    gamestate = GameState(config)
    # describes the fences (targets) in math_config.json; the stat sheet reads them even when game_weights is used
    OptimizationSetup(config)

    if step in ("sims", "all"):
        create_books(gamestate, config, num_sim_args, batching_size, num_threads, compression, profiling)
        generate_configs(gamestate)

    if step in ("opt", "all", "rustopt"):
        if step == "rustopt":
            from optimization_program.run_script import OptimizationExecution

            OptimizationExecution().run_all_modes(config, target_modes, rust_threads)
        else:
            apply_weights(config, target_modes)
        generate_configs(gamestate)
        create_stat_sheet(gamestate, custom_keys=[{"symbol": "scatter"}])
        os.chdir(PROJECT_PATH)  # the RGS checks write stats_summary.json relative to math-sdk/
        execute_all_tests(config)
