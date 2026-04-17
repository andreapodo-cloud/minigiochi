"""
utils/game_manager.py
Gestisce l'esecuzione di una partita in un thread separato,
coordinando giocatori umani, computer e la classifica.
"""

import threading
import time
from games.base_game import BaseGame, GameMode, GameResult
from players.player import Player, HumanPlayer, ComputerPlayer
from utils.classifica import Classifica


class GameManager:
    """
    Esegue una partita in un thread dedicato.
    Espone callback per notificare la GUI degli aggiornamenti.
    """

    def __init__(self, game: BaseGame, player1: Player, player2: Player,
                 classifica: Classifica):
        self.game = game
        self.players = {1: player1, 2: player2}
        self.classifica = classifica
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()

        # Callback (impostati dalla GUI)
        self.on_board_update = None    # fn(game) → None
        self.on_game_over = None       # fn(result, game) → None
        self.on_player_change = None   # fn(player_num) → None
        self.on_error = None           # fn(msg) → None

    def start(self):
        """Avvia la partita in un thread separato."""
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        """Interrompe la partita (abbandono)."""
        self._stop_event.set()
        # Sblocca eventuali giocatori umani in attesa
        for p in self.players.values():
            if isinstance(p, HumanPlayer):
                p.cancel_move()

    def _run(self):
        """Loop principale della partita."""
        try:
            while not self.game.is_game_over() and not self._stop_event.is_set():
                pnum = self.game.current_player
                player = self.players[pnum]

                if self.on_player_change:
                    self.on_player_change(pnum)

                # CPU: calcola mossa nel thread corrente (già con delay interno)
                # Human: get_move blocca fino alla GUI
                move = player.get_move(self.game)

                if self._stop_event.is_set():
                    break

                with self._lock:
                    if self.game.is_valid_move(move):
                        self.game.apply_move(move)
                    else:
                        # Mossa non valida (es. click fuori griglia)
                        continue

                if self.on_board_update:
                    self.on_board_update(self.game)

            if not self._stop_event.is_set():
                self._finalize()

        except Exception as e:
            if self.on_error:
                self.on_error(str(e))

    def _finalize(self):
        """Registra il risultato nella classifica e notifica la GUI."""
        result = self.game.result
        game_name = self.game.name
        p1 = self.players[1].name
        p2 = self.players[2].name

        if result == GameResult.PLAYER1_WIN:
            self.classifica.aggiorna_risultato(p1, vittoria=True, pareggio=False, gioco=game_name)
            self.classifica.aggiorna_risultato(p2, vittoria=False, pareggio=False, gioco=game_name)
        elif result == GameResult.PLAYER2_WIN:
            self.classifica.aggiorna_risultato(p2, vittoria=True, pareggio=False, gioco=game_name)
            self.classifica.aggiorna_risultato(p1, vittoria=False, pareggio=False, gioco=game_name)
        elif result == GameResult.DRAW:
            self.classifica.aggiorna_risultato(p1, vittoria=False, pareggio=True, gioco=game_name)
            self.classifica.aggiorna_risultato(p2, vittoria=False, pareggio=True, gioco=game_name)

        if self.on_game_over:
            self.on_game_over(result, self.game)

    def set_human_move(self, player_num: int, move):
        """Chiamato dalla GUI per fornire la mossa di un giocatore umano."""
        p = self.players[player_num]
        if isinstance(p, HumanPlayer):
            p.set_move(move)

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()


class SystemClock(threading.Thread):
    """Thread che aggiorna l'orologio di sistema ogni secondo (per la GUI)."""

    def __init__(self, callback):
        super().__init__(daemon=True)
        self.callback = callback
        self._stop = threading.Event()

    def run(self):
        while not self._stop.is_set():
            self.callback(time.strftime("%H:%M:%S"))
            time.sleep(1)

    def stop(self):
        self._stop.set()
