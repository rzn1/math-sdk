"""Simulate only (no optimizer). Usage: python run_sims_only.py [sims_per_mode] [threads]

Run from this folder. Writes library/ (compressed books + lookup tables + configs)."""
import sys

sys.path.insert(0, "../..")
from gamestate import GameState
from game_config import GameConfig
from src.state.run_sims import create_books
from src.write_data.write_configs import generate_configs

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    threads = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    config = GameConfig()
    gamestate = GameState(config)
    batch = max(1, n // threads)
    create_books(gamestate, config, {"base": n, "bonus": n}, batch, threads, True, False)
    generate_configs(gamestate)
