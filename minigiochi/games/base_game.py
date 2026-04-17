"""
base_game.py
Classe astratta base per tutti i minigiochi della piattaforma.
"""

from abc import ABC, abstractmethod
from enum import Enum


class GameMode(Enum):
    PVP = "Giocatore vs Giocatore"
    PVC = "Giocatore vs Computer"
    CVC = "Computer vs Computer"


class GameResult(Enum):
    PLAYER1_WIN = 1
    PLAYER2_WIN = 2
    DRAW = 0
    ONGOING = -1


class BaseGame(ABC):
    """Classe astratta base per tutti i giochi."""

    def __init__(self, player1_name: str, player2_name: str, mode: GameMode):
        self.player1_name = player1_name
        self.player2_name = player2_name
        self.mode = mode
        self.result = GameResult.ONGOING
        self.current_player = 1
        self._move_count = 0

    @abstractmethod
    def initialize_board(self):
        """Inizializza il tabellone/stato di gioco."""
        pass

    @abstractmethod
    def is_valid_move(self, move) -> bool:
        """Verifica se una mossa è valida."""
        pass

    @abstractmethod
    def apply_move(self, move):
        """Applica una mossa al gioco."""
        pass

    @abstractmethod
    def check_win(self) -> GameResult:
        """Controlla se c'è un vincitore."""
        pass

    @abstractmethod
    def get_computer_move(self):
        """Calcola la mossa del computer."""
        pass

    @abstractmethod
    def get_board_state(self) -> list:
        """Restituisce lo stato attuale del tabellone."""
        pass

    def switch_player(self):
        """Alterna il giocatore corrente."""
        self.current_player = 2 if self.current_player == 1 else 1

    def get_current_player_name(self) -> str:
        return self.player1_name if self.current_player == 1 else self.player2_name

    def is_game_over(self) -> bool:
        return self.result != GameResult.ONGOING

    @property
    def name(self) -> str:
        return self.__class__.__name__

    def __str__(self):
        return f"{self.name} [{self.mode.value}]: {self.player1_name} vs {self.player2_name}"
