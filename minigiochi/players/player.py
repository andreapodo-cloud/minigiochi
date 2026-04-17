"""
players/player.py
Gerarchia di classi giocatore: astratta, umana, computer.
"""

from abc import ABC, abstractmethod
import threading
import time
import random


class Player(ABC):
    """Classe astratta per un giocatore generico."""

    def __init__(self, name: str):
        self.name = name
        self.wins = 0
        self.losses = 0
        self.draws = 0

    @abstractmethod
    def get_move(self, game_state, valid_moves=None):
        """Restituisce la mossa del giocatore."""
        pass

    @property
    def total_games(self) -> int:
        return self.wins + self.losses + self.draws

    @property
    def score(self) -> int:
        return self.wins * 3 + self.draws

    def record_win(self):
        self.wins += 1

    def record_loss(self):
        self.losses += 1

    def record_draw(self):
        self.draws += 1

    def __str__(self):
        return f"{self.name} [V:{self.wins} P:{self.losses} D:{self.draws}]"

    def __repr__(self):
        return f"{self.__class__.__name__}('{self.name}')"


class HumanPlayer(Player):
    """Giocatore umano: la mossa viene fornita dall'interfaccia GUI."""

    def __init__(self, name: str):
        super().__init__(name)
        self._pending_move = None
        self._move_event = threading.Event()

    def get_move(self, game_state, valid_moves=None):
        """Blocca finché la GUI non imposta la mossa."""
        self._move_event.clear()
        self._move_event.wait()
        move = self._pending_move
        self._pending_move = None
        return move

    def set_move(self, move):
        """Chiamato dalla GUI per fornire la mossa."""
        self._pending_move = move
        self._move_event.set()

    def cancel_move(self):
        """Annulla l'attesa (es. al timeout)."""
        self._pending_move = None
        self._move_event.set()


class ComputerPlayer(Player):
    """Giocatore automatico con ritardo simulato."""

    DEFAULT_DELAY = 0.6  # secondi

    def __init__(self, name: str = "CPU", delay: float = DEFAULT_DELAY):
        super().__init__(name)
        self.delay = delay

    def get_move(self, game, valid_moves=None):
        """Calcola la mossa con ritardo simulato per rendere il gioco leggibile."""
        time.sleep(self.delay)
        return game.get_computer_move()


class TimerPlayer(HumanPlayer):
    """Giocatore umano con timer: se scade il tempo, mossa automatica."""

    def __init__(self, name: str, time_limit: float = 30.0):
        super().__init__(name)
        self.time_limit = time_limit
        self._timer_thread = None
        self.timed_out = False

    def get_move(self, game_state, valid_moves=None):
        self.timed_out = False
        self._move_event.clear()
        self._timer_thread = threading.Timer(self.time_limit, self._on_timeout,
                                             args=[valid_moves])
        self._timer_thread.start()
        self._move_event.wait()
        if self._timer_thread.is_alive():
            self._timer_thread.cancel()
        return self._pending_move

    def _on_timeout(self, valid_moves):
        self.timed_out = True
        if valid_moves:
            self._pending_move = random.choice(valid_moves)
        self._move_event.set()

    def cancel_move(self):
        if self._timer_thread and self._timer_thread.is_alive():
            self._timer_thread.cancel()
        super().cancel_move()
