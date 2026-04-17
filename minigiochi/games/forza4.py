"""
forza4.py
Implementazione del Forza 4 semplificato (6 righe x 7 colonne, vince chi fa 4 in fila).
"""

import random
from games.base_game import BaseGame, GameMode, GameResult


class Forza4(BaseGame):
    """Gioco Forza 4 semplificato."""

    ROWS = 6
    COLS = 7
    EMPTY = 0
    PLAYER1 = 1
    PLAYER2 = 2
    SYMBOLS = {0: ".", 1: "R", 2: "Y"}

    def __init__(self, player1_name: str, player2_name: str, mode: GameMode):
        super().__init__(player1_name, player2_name, mode)
        self.board = [[self.EMPTY]*self.COLS for _ in range(self.ROWS)]
        self.initialize_board()

    def initialize_board(self):
        self.board = [[self.EMPTY]*self.COLS for _ in range(self.ROWS)]
        self.result = GameResult.ONGOING
        self.current_player = 1
        self._move_count = 0

    def is_valid_move(self, move) -> bool:
        col = move if isinstance(move, int) else move[0]
        return 0 <= col < self.COLS and self.board[0][col] == self.EMPTY

    def apply_move(self, move):
        col = move if isinstance(move, int) else move[0]
        if not self.is_valid_move(col):
            return
        for row in range(self.ROWS - 1, -1, -1):
            if self.board[row][col] == self.EMPTY:
                self.board[row][col] = self.current_player
                self._move_count += 1
                break
        self.result = self.check_win()
        if self.result == GameResult.ONGOING:
            self.switch_player()

    def _count_line(self, board, row, col, dr, dc, player) -> int:
        count = 0
        r, c = row, col
        while 0 <= r < self.ROWS and 0 <= c < self.COLS and board[r][c] == player:
            count += 1
            r += dr
            c += dc
        return count

    def _check_four(self, board, player) -> bool:
        directions = [(0,1),(1,0),(1,1),(1,-1)]
        for r in range(self.ROWS):
            for c in range(self.COLS):
                if board[r][c] == player:
                    for dr, dc in directions:
                        if self._count_line(board, r, c, dr, dc, player) >= 4:
                            return True
        return False

    def check_win(self) -> GameResult:
        if self._check_four(self.board, self.PLAYER1):
            return GameResult.PLAYER1_WIN
        if self._check_four(self.board, self.PLAYER2):
            return GameResult.PLAYER2_WIN
        if self._move_count >= self.ROWS * self.COLS:
            return GameResult.DRAW
        return GameResult.ONGOING

    def get_computer_move(self):
        """Strategia: vinci > blocca > centro > random."""
        me = self.current_player
        opp = 2 if me == 1 else 1
        valid_cols = [c for c in range(self.COLS) if self.is_valid_move(c)]
        # Prova a vincere
        for col in valid_cols:
            test = [row[:] for row in self.board]
            for row in range(self.ROWS-1, -1, -1):
                if test[row][col] == self.EMPTY:
                    test[row][col] = me
                    break
            if self._check_four(test, me):
                return col
        # Blocca
        for col in valid_cols:
            test = [row[:] for row in self.board]
            for row in range(self.ROWS-1, -1, -1):
                if test[row][col] == self.EMPTY:
                    test[row][col] = opp
                    break
            if self._check_four(test, opp):
                return col
        # Preferisci il centro
        center = self.COLS // 2
        if center in valid_cols:
            return center
        return random.choice(valid_cols)

    def get_board_state(self) -> list:
        return [row[:] for row in self.board]

    def get_symbol(self, row, col) -> str:
        return self.SYMBOLS[self.board[row][col]]

    @property
    def name(self) -> str:
        return "Forza 4"
