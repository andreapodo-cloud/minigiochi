"""
battaglia_navale.py
Implementazione della Battaglia Navale su griglia 5x5.
Navi: 1x da 3, 2x da 2 (totale 7 celle).
"""

import random
from games.base_game import BaseGame, GameMode, GameResult


class BattagliaNavale(BaseGame):
    """Battaglia Navale 5x5."""

    SIZE = 5
    EMPTY = 0
    SHIP = 1
    HIT = 2
    MISS = 3
    SHIPS = [3, 2, 2]  # 1 nave da 3, 2 navi da 2

    def __init__(self, player1_name: str, player2_name: str, mode: GameMode):
        super().__init__(player1_name, player2_name, mode)
        self.boards = {1: None, 2: None}        # griglia con navi reali
        self.views = {1: None, 2: None}          # vista degli attacchi fatti DA quel giocatore
        self.ship_cells = {1: set(), 2: set()}   # celle nave per ciascun giocatore
        self.hits = {1: 0, 2: 0}                 # colpi a segno FATTI da ciascun giocatore
        self.total_ship_cells = sum(self.SHIPS)  # 7
        self.initialize_board()

    def initialize_board(self):
        for p in [1, 2]:
            self.boards[p] = [[self.EMPTY] * self.SIZE for _ in range(self.SIZE)]
            self.views[p] = [[self.EMPTY] * self.SIZE for _ in range(self.SIZE)]
            self.ship_cells[p] = set()
            self.hits[p] = 0
            self._place_ships_random(p)
        self.result = GameResult.ONGOING
        self.current_player = 1
        self._move_count = 0

    def reset_for_manual_placement(self):
        """Resetta le griglie per consentire il posizionamento manuale."""
        for p in [1, 2]:
            self.boards[p] = [[self.EMPTY] * self.SIZE for _ in range(self.SIZE)]
            self.views[p] = [[self.EMPTY] * self.SIZE for _ in range(self.SIZE)]
            self.ship_cells[p] = set()
            self.hits[p] = 0
        self.result = GameResult.ONGOING
        self.current_player = 1
        self._move_count = 0

    def _place_ships_random(self, player: int):
        """Posiziona le navi in modo casuale per un giocatore."""
        self.boards[player] = [[self.EMPTY] * self.SIZE for _ in range(self.SIZE)]
        self.ship_cells[player] = set()
        for length in self.SHIPS:
            placed = False
            attempts = 0
            while not placed and attempts < 1000:
                attempts += 1
                horiz = random.choice([True, False])
                if horiz:
                    r = random.randint(0, self.SIZE - 1)
                    c = random.randint(0, self.SIZE - length)
                    cells = [(r, c + i) for i in range(length)]
                else:
                    r = random.randint(0, self.SIZE - length)
                    c = random.randint(0, self.SIZE - 1)
                    cells = [(r + i, c) for i in range(length)]
                if all(self.boards[player][rr][cc] == self.EMPTY for rr, cc in cells):
                    for rr, cc in cells:
                        self.boards[player][rr][cc] = self.SHIP
                        self.ship_cells[player].add((rr, cc))
                    placed = True

    def place_ships_manual(self, player: int, ship_cells: list):
        """
        Posiziona le navi manualmente per un giocatore.
        ship_cells: lista di tuple (r, c) che compongono le navi.
        """
        self.boards[player] = [[self.EMPTY] * self.SIZE for _ in range(self.SIZE)]
        self.ship_cells[player] = set()
        for r, c in ship_cells:
            if 0 <= r < self.SIZE and 0 <= c < self.SIZE:
                self.boards[player][r][c] = self.SHIP
                self.ship_cells[player].add((r, c))

    def is_valid_move(self, move) -> bool:
        """La mossa è la coordinata (row, col) della cella da attaccare."""
        row, col = move
        # Il giocatore corrente attacca il tabellone dell'avversario.
        # views[current_player] registra gli attacchi fatti dal giocatore corrente.
        return (0 <= row < self.SIZE and 0 <= col < self.SIZE and
                self.views[self.current_player][row][col] == self.EMPTY)

    def apply_move(self, move):
        row, col = move
        if not self.is_valid_move(move):
            return
        attacker = self.current_player
        defender = 2 if attacker == 1 else 1
        self._move_count += 1

        # Controlla se la cella colpita appartiene alle navi del difensore
        if (row, col) in self.ship_cells[defender]:
            self.views[attacker][row][col] = self.HIT
            self.hits[attacker] += 1  # l'attaccante ha fatto un colpo a segno
        else:
            self.views[attacker][row][col] = self.MISS

        self.result = self.check_win()
        if self.result == GameResult.ONGOING:
            self.switch_player()

    def check_win(self) -> GameResult:
        """
        Il giocatore 1 vince se ha colpito tutte le navi del giocatore 2
        (cioè hits[1] >= total_ship_cells).
        Il giocatore 2 vince se ha colpito tutte le navi del giocatore 1.
        """
        if self.hits[1] >= self.total_ship_cells:
            return GameResult.PLAYER1_WIN
        if self.hits[2] >= self.total_ship_cells:
            return GameResult.PLAYER2_WIN
        return GameResult.ONGOING

    def get_computer_move(self):
        """
        Strategia: prima attacca le celle adiacenti a un HIT,
        altrimenti sceglie una cella casuale non ancora attaccata.
        """
        attacker = self.current_player
        # Cerca celle adiacenti a HIT nella vista dell'attaccante
        for r in range(self.SIZE):
            for c in range(self.SIZE):
                if self.views[attacker][r][c] == self.HIT:
                    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        nr, nc = r + dr, c + dc
                        if (0 <= nr < self.SIZE and 0 <= nc < self.SIZE and
                                self.views[attacker][nr][nc] == self.EMPTY):
                            return (nr, nc)
        # Altrimenti cella casuale non ancora attaccata
        empty = [(r, c) for r in range(self.SIZE) for c in range(self.SIZE)
                 if self.views[attacker][r][c] == self.EMPTY]
        return random.choice(empty) if empty else None

    def get_board_state(self) -> list:
        return [row[:] for row in self.boards[self.current_player]]

    def get_view_state(self, player: int) -> list:
        """Restituisce la mappa degli attacchi fatti dal giocatore `player`."""
        return [row[:] for row in self.views[player]]

    def can_place_ship(self, player: int, cells: list) -> bool:
        """Verifica se è possibile piazzare una nave nelle celle indicate."""
        for r, c in cells:
            if not (0 <= r < self.SIZE and 0 <= c < self.SIZE):
                return False
            if self.boards[player][r][c] != self.EMPTY:
                return False
        return True

    def count_placed_cells(self, player: int) -> int:
        """Conta quante celle nave sono state piazzate per un giocatore."""
        return len(self.ship_cells[player])

    @property
    def name(self) -> str:
        return "Battaglia Navale"