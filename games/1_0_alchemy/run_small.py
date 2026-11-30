"""Small debug run: uncompressed books, no optimization. Run from this folder."""
import sys
sys.path.insert(0, "../..")
from gamestate import GameState
from game_config import GameConfig
from src.state.run_sims import create_books
from src.write_data.write_configs import generate_configs

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    config = GameConfig()
    gamestate = GameState(config)
    create_books(gamestate, config, {"base": n, "bonus": n}, n, 1, False, False)
    generate_configs(gamestate)
