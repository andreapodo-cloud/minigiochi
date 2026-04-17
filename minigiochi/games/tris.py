"""
tris.py
Implementazione del gioco Tris (Tic-Tac-Toe) 3x3.
"""

import random
from games.base_game import BaseGame, GameMode, GameResult


class Tris(BaseGame):
    """Gioco del Tris su griglia 3x3."""

    EMPTY = 0
    PLAYER1 = 1
    PLAYER2 = 2
    SYMBOLS = {0: ".", 1: "X", 2: "O"}
    WIN_LINES = [
        [(0,0),(0,1),(0,2)],
        [(1,0),(1,1),(1,2)],
        [(2,0),(2,1),(2,2)],
        [(0,0),(1,0),(2,0)],
        [(0,1),(1,1),(2,1)],
        [(0,2),(1,2),(2,2)],
        [(0,0),(1,1),(2,2)],
        [(0,2),(1,1),(2,0)],
    ]

    def __init__(self, player1_name: str, player2_name: str, mode: GameMode):
        super().__init__(player1_name, player2_name, mode)
        self.board = [[self.EMPTY]*3 for _ in range(3)]
        self.initialize_board()

    def initialize_board(self):
        self.board = [[self.EMPTY]*3 for _ in range(3)]
        self.result = GameResult.ONGOING
        self.current_player = 1
        self._move_count = 0

    def is_valid_move(self, move) -> bool:
        row, col = move
        return (0 <= row < 3 and 0 <= col < 3 and
                self.board[row][col] == self.EMPTY)

    def apply_move(self, move):
        row, col = move
        if self.is_valid_move(move):
            self.board[row][col] = self.current_player
            self._move_count += 1
            self.result = self.check_win()
            if self.result == GameResult.ONGOING:
                self.switch_player()

    def check_win(self) -> GameResult:
        for line in self.WIN_LINES:
            vals = [self.board[r][c] for r, c in line]
            if vals[0] != self.EMPTY and all(v == vals[0] for v in vals):
                return GameResult.PLAYER1_WIN if vals[0] == 1 else GameResult.PLAYER2_WIN
        if self._move_count >= 9:
            return GameResult.DRAW
        return GameResult.ONGOING

    def get_computer_move(self):
        """Strategia: vinci se puoi, blocca avversario, altrimenti random."""
        me = self.current_player
        opp = 2 if me == 1 else 1
        # Prova a vincere
        for line in self.WIN_LINES:
            vals = [(r, c, self.board[r][c]) for r, c in line]
            mine = [v for v in vals if v[2] == me]
            empty = [v for v in vals if v[2] == self.EMPTY]
            if len(mine) == 2 and len(empty) == 1:
                return (empty[0][0], empty[0][1])
        # Blocca avversario
        for line in self.WIN_LINES:
            vals = [(r, c, self.board[r][c]) for r, c in line]
            opp_vals = [v for v in vals if v[2] == opp]
            empty = [v for v in vals if v[2] == self.EMPTY]
            if len(opp_vals) == 2 and len(empty) == 1:
                return (empty[0][0], empty[0][1])
        # Centro
        if self.board[1][1] == self.EMPTY:
            return (1, 1)
        # Random
        empty_cells = [(r, c) for r in range(3) for c in range(3)
                       if self.board[r][c] == self.EMPTY]
        return random.choice(empty_cells) if empty_cells else None

    def get_board_state(self) -> list:
        return [row[:] for row in self.board]

    def get_symbol(self, row, col) -> str:
        return self.SYMBOLS[self.board[row][col]]

    @property
    def name(self) -> str:
        return "Tris"
