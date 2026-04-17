"""
giochi_probabilita.py
Giochi di probabilità: Somma Dadi, Indovina Numero, Tombola Semplificata.
"""

import random
from games.base_game import BaseGame, GameMode, GameResult


# ──────────────────────────────────────────────
class SommaDadi(BaseGame):
    """Scommetti sulla somma del lancio di due dadi (1-6 ciascuno)."""

    MIN_SUM = 2
    MAX_SUM = 12

    def __init__(self, player1_name: str, player2_name: str, mode: GameMode):
        super().__init__(player1_name, player2_name, mode)
        self.bets = {1: None, 2: None}
        self.dice = (0, 0)
        self.actual_sum = 0
        self.initialize_board()

    def initialize_board(self):
        self.bets = {1: None, 2: None}
        self.dice = (0, 0)
        self.actual_sum = 0
        self.result = GameResult.ONGOING
        self.current_player = 1
        self._move_count = 0

    def is_valid_move(self, move) -> bool:
        return isinstance(move, int) and self.MIN_SUM <= move <= self.MAX_SUM

    def apply_move(self, move):
        self.bets[self.current_player] = move
        self._move_count += 1
        if self._move_count < 2:
            self.switch_player()
        else:
            self._roll_and_resolve()

    def _roll_and_resolve(self):
        d1, d2 = random.randint(1,6), random.randint(1,6)
        self.dice = (d1, d2)
        self.actual_sum = d1 + d2
        diff1 = abs(self.bets[1] - self.actual_sum)
        diff2 = abs(self.bets[2] - self.actual_sum)
        if diff1 < diff2:
            self.result = GameResult.PLAYER1_WIN
        elif diff2 < diff1:
            self.result = GameResult.PLAYER2_WIN
        else:
            self.result = GameResult.DRAW

    def get_computer_move(self):
        # Scommessa statistica: la somma più probabile è 7
        return 7

    def get_board_state(self) -> list:
        return [self.bets[1], self.bets[2], self.dice, self.actual_sum]

    @property
    def name(self) -> str:
        return "Somma Dadi"


# ──────────────────────────────────────────────
class IndovinaNumero(BaseGame):
    """Indovina il numero uscito dal lancio di un dado (1-6). Vince chi si avvicina di più."""

    def __init__(self, player1_name: str, player2_name: str, mode: GameMode):
        super().__init__(player1_name, player2_name, mode)
        self.guesses = {1: None, 2: None}
        self.secret = 0
        self.initialize_board()

    def initialize_board(self):
        self.guesses = {1: None, 2: None}
        self.secret = 0
        self.result = GameResult.ONGOING
        self.current_player = 1
        self._move_count = 0

    def is_valid_move(self, move) -> bool:
        return isinstance(move, int) and 1 <= move <= 6

    def apply_move(self, move):
        self.guesses[self.current_player] = move
        self._move_count += 1
        if self._move_count < 2:
            self.switch_player()
        else:
            self._reveal()

    def _reveal(self):
        self.secret = random.randint(1, 6)
        diff1 = abs(self.guesses[1] - self.secret)
        diff2 = abs(self.guesses[2] - self.secret)
        if diff1 < diff2:
            self.result = GameResult.PLAYER1_WIN
        elif diff2 < diff1:
            self.result = GameResult.PLAYER2_WIN
        else:
            self.result = GameResult.DRAW

    def get_computer_move(self):
        return random.randint(1, 6)

    def get_board_state(self) -> list:
        return [self.guesses[1], self.guesses[2], self.secret]

    @property
    def name(self) -> str:
        return "Indovina Numero"


# ──────────────────────────────────────────────
class Tombola(BaseGame):
    """
    Tombola semplificata: vengono estratti 5 numeri tra i primi N (default 15).
    Ogni giocatore ha una schedina con 5 numeri scelti a caso.
    Vince chi completa prima ambo (2 numeri estratti), poi terno (3).
    Punti: terno=3, ambo=1, pareggio=0.
    """

    def __init__(self, player1_name: str, player2_name: str, mode: GameMode,
                 n_max: int = 15):
        super().__init__(player1_name, player2_name, mode)
        self.n_max = n_max
        self.n_estrazione = 5
        self.cards = {1: [], 2: []}
        self.extracted = []
        self.scores = {1: 0, 2: 0}
        self.ambo_done = {1: False, 2: False}
        self.terno_done = {1: False, 2: False}
        self.initialize_board()

    def initialize_board(self):
        pool = list(range(1, self.n_max + 1))
        self.cards[1] = sorted(random.sample(pool, 5))
        self.cards[2] = sorted(random.sample(pool, 5))
        self.extracted = []
        self.scores = {1: 0, 2: 0}
        self.ambo_done = {1: False, 2: False}
        self.terno_done = {1: False, 2: False}
        self.result = GameResult.ONGOING
        self.current_player = 1
        self._move_count = 0

    def is_valid_move(self, move) -> bool:
        # La mossa è l'estrazione (nessun input utente richiesto)
        return True

    def apply_move(self, move=None):
        """Estrae un numero e aggiorna lo stato."""
        remaining = [n for n in range(1, self.n_max+1) if n not in self.extracted]
        if not remaining:
            self.result = self._final_result()
            return
        num = random.choice(remaining)
        self.extracted.append(num)
        self._move_count += 1
        self._update_scores()
        if self._move_count >= self.n_estrazione or self._all_terni_done():
            self.result = self._final_result()

    def _hits(self, player: int) -> int:
        return len(set(self.cards[player]) & set(self.extracted))

    def _update_scores(self):
        for p in [1, 2]:
            h = self._hits(p)
            if h >= 3 and not self.terno_done[p]:
                self.scores[p] += 3
                self.terno_done[p] = True
            elif h >= 2 and not self.ambo_done[p]:
                self.scores[p] += 1
                self.ambo_done[p] = True

    def _all_terni_done(self):
        return self.terno_done[1] and self.terno_done[2]

    def _final_result(self) -> GameResult:
        if self.scores[1] > self.scores[2]:
            return GameResult.PLAYER1_WIN
        elif self.scores[2] > self.scores[1]:
            return GameResult.PLAYER2_WIN
        return GameResult.DRAW

    def get_computer_move(self):
        return None  # Tombola è automatica

    def get_board_state(self) -> list:
        return {
            "cards": self.cards,
            "extracted": self.extracted,
            "scores": self.scores,
            "ambo": self.ambo_done,
            "terno": self.terno_done,
        }

    @property
    def name(self) -> str:
        return "Tombola"
