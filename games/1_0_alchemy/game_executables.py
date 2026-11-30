from game_calculations import GameCalculations
from src.calculations.cluster import Cluster
from collections import Counter
from game_events import update_grid_mult_event, transmute_event
from src.events.events import update_freespin_event


class GameExecutables(GameCalculations):
    """Game dependent grouped functions."""

    def reset_grid_mults(self):
        """Initialize all grid position multipliers."""
        self.position_multipliers = [
            [0 for _ in range(self.config.num_rows[reel])] for reel in range(self.config.num_reels)
        ]

    def update_grid_mults(self):
        """All positions start with 1x. If there is a win in that position, the grid point
        is 'activated' and all subsequent wins on that position will double the grid value."""
        if self.win_data["totalWin"] > 0:
            for win in self.win_data["wins"]:
                for pos in win["positions"]:
                    if self.position_multipliers[pos["reel"]][pos["row"]] == 0:
                        self.position_multipliers[pos["reel"]][pos["row"]] = 1
                    else:
                        self.position_multipliers[pos["reel"]][pos["row"]] += 1
                        self.position_multipliers[pos["reel"]][pos["row"]] = min(
                            self.position_multipliers[pos["reel"]][pos["row"]], self.config.maximum_board_mult
                        )
            update_grid_mult_event(self)

    def get_clusters_update_wins(self):
        """Find clusters on board and update win manager."""
        clusters = Cluster.get_clusters(self.board, "wild")
        return_data = {
            "totalWin": 0,
            "wins": [],
        }
        self.board, self.win_data = self.evaluate_clusters_with_grid(
            config=self.config,
            board=self.board,
            clusters=clusters,
            pos_mult_grid=self.position_multipliers,
            global_multiplier=self.global_multiplier,
            return_data=return_data,
        )

        Cluster.record_cluster_wins(self)
        self.win_manager.update_spinwin(self.win_data["totalWin"])
        self.win_manager.tumble_win = self.win_data["totalWin"]

    def update_freespin(self) -> None:
        """Called before a new reveal during freegame."""
        self.fs += 1
        update_freespin_event(self)
        self.win_manager.reset_spin_win()
        self.tumblewin_mult = 0
        self.win_data = {}

    # ---- Alchemy: Catalyst transmutation -------------------------------------------------

    def catalyst_radius(self) -> int:
        """Philosopher's Stone mode: in the free game catalysts reach all 8 surrounding cells."""
        return 2 if self.gametype == self.config.freegame_type else 1

    def _catalyst_neighbours(self, reel: int, row: int) -> list:
        """Orthogonal neighbours (radius 1) or full 3x3 surround (radius 2), inside the board."""
        deltas = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if self.catalyst_radius() == 2:
            deltas += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        out = []
        for dr, dc in deltas:
            r, c = reel + dr, row + dc
            if 0 <= r < self.config.num_reels and 0 <= c < self.config.num_rows[r]:
                out.append((r, c))
        return out

    def apply_transmutations(self) -> bool:
        """Every Catalyst on the board becomes the most common plain symbol around it and converts
        its plain neighbours to match, in reading order (reel-major). Wilds, scatters and other
        catalysts are never converted. A catalyst with no plain neighbour stays a catalyst.
        Emits one `transmute` event if anything changed. Returns True if the board changed."""
        rank = {name: i for i, name in enumerate(self.config.symbol_rank)}
        catalysts = []
        for reel in range(self.config.num_reels):
            for row in range(self.config.num_rows[reel]):
                if not self.board[reel][row].check_attribute("catalyst"):
                    continue
                plain = [
                    (r, c)
                    for r, c in self._catalyst_neighbours(reel, row)
                    if not self.board[r][c].defn.special
                ]
                if not plain:
                    continue
                counts = Counter(self.board[r][c].name for r, c in plain)
                target = min(counts, key=lambda n: (-counts[n], rank.get(n, 99)))
                converted = []
                for r, c in plain:
                    if self.board[r][c].name != target:
                        converted.append({"reel": r, "row": c, "from": self.board[r][c].name, "to": target})
                        self.board[r][c] = self.create_symbol(target)
                self.board[reel][row] = self.create_symbol(target)
                catalysts.append({"reel": reel, "row": row, "symbol": target, "converted": converted})

        if not catalysts:
            return False
        self.get_special_symbols_on_board()
        self.record(
            {
                "kind": sum(len(c["converted"]) for c in catalysts),
                "symbol": "catalyst",
                "gametype": self.gametype,
            }
        )
        transmute_event(self, catalysts)
        return True
