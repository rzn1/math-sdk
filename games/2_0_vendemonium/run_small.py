"""Small debug run: uncompressed books, no optimizer. Run from this folder.

    python run_small.py [sims_per_mode] [modes, comma separated] [threads]
"""
import sys

sys.path.insert(0, "../..")
from gamestate import GameState
from game_config import GameConfig
from src.state.run_sims import create_books
from src.write_data.write_configs import generate_configs

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    modes = sys.argv[2].split(",") if len(sys.argv) > 2 else ["base", "extra_coin", "after_hours", "possessed_start"]
    threads = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    config = GameConfig()
    gamestate = GameState(config)
    create_books(gamestate, config, {m: n for m in modes}, max(1, n // threads), threads, False, False)
    generate_configs(gamestate)
