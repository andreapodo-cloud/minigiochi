"""
main.py
Entry point della piattaforma minigiochi.
Interfaccia grafica con Pygame.
"""

import pygame
import sys
import threading
import time
from datetime import datetime

from games.base_game import GameMode, GameResult
from games.tris import Tris
from games.forza4 import Forza4
from games.battaglia_navale import BattagliaNavale
from games.giochi_probabilita import SommaDadi, IndovinaNumero, Tombola
from players.player import HumanPlayer, ComputerPlayer
from utils.classifica import Classifica
from utils.game_manager import GameManager, SystemClock

# ── Costanti ──────────────────────────────────────────────────────────────────
W, H = 1024, 720
FPS = 60

# Palette
BG       = (15, 15, 30)
PANEL    = (25, 25, 50)
ACCENT   = (100, 200, 255)
ACCENT2  = (255, 160, 80)
GREEN    = (80, 220, 120)
RED      = (220, 80, 80)
YELLOW   = (255, 220, 60)
WHITE    = (240, 240, 255)
GRAY     = (120, 120, 150)
DARK     = (10, 10, 20)
CELL_BG  = (35, 35, 65)
HOVER    = (50, 50, 90)

GAME_LIST = [
    ("Tris", Tris),
    ("Forza 4", Forza4),
    ("Battaglia Navale", BattagliaNavale),
    ("Somma Dadi", SommaDadi),
    ("Indovina Numero", IndovinaNumero),
    ("Tombola", Tombola),
]

MODE_LIST = [
    ("Giocatore vs Giocatore", GameMode.PVP),
    ("Giocatore vs Computer",  GameMode.PVC),
    ("Computer vs Computer",   GameMode.CVC),
]


# ── Helper GUI ────────────────────────────────────────────────────────────────
def draw_rounded_rect(surf, color, rect, radius=12, border=0, border_color=None):
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border and border_color:
        pygame.draw.rect(surf, border_color, rect, border, border_radius=radius)


def draw_text(surf, text, font, color, x, y, center=False):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    surf.blit(img, rect)
    return rect


class Button:
    def __init__(self, rect, text, font, color=ACCENT, text_color=DARK,
                 hover_color=None, radius=10):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.font = font
        self.color = color
        self.text_color = text_color
        self.hover_color = hover_color or tuple(min(255, c+40) for c in color)
        self.radius = radius
        self._hovered = False

    def draw(self, surf):
        col = self.hover_color if self._hovered else self.color
        draw_rounded_rect(surf, col, self.rect, self.radius)
        draw_text(surf, self.text, self.font, self.text_color,
                  self.rect.centerx, self.rect.centery, center=True)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self._hovered = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and self._hovered:
            return True
        return False


# ── Schermate ─────────────────────────────────────────────────────────────────
class Screen:
    def __init__(self, app):
        self.app = app

    def handle_event(self, event): pass
    def update(self): pass
    def draw(self, surf): pass


class MenuScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.game_buttons = []
        self.mode_buttons = []
        self.selected_game_idx = 0
        self.selected_mode_idx = 0
        self._build_buttons()

    def _build_buttons(self):
        f = self.app.font_sm
        # Giochi (colonna sinistra)
        for i, (name, _) in enumerate(GAME_LIST):
            rect = (60, 200 + i * 60, 280, 46)
            self.game_buttons.append(Button(rect, name, f, PANEL, ACCENT))
        # Modalità (colonna destra)
        for i, (name, _) in enumerate(MODE_LIST):
            rect = (400, 200 + i * 60, 340, 46)
            self.mode_buttons.append(Button(rect, name, f, PANEL, ACCENT2))
        # Bottoni azione
        self.btn_play = Button((60, 600, 200, 50), "▶  GIOCA", self.app.font_md,
                               GREEN, DARK)
        self.btn_rank = Button((280, 600, 200, 50), "🏆 CLASSIFICA", self.app.font_md,
                               ACCENT2, DARK)

    def handle_event(self, event):
        for i, btn in enumerate(self.game_buttons):
            if btn.handle_event(event):
                self.selected_game_idx = i
        for i, btn in enumerate(self.mode_buttons):
            if btn.handle_event(event):
                self.selected_mode_idx = i
        if self.btn_play.handle_event(event):
            self.app.start_game(self.selected_game_idx, self.selected_mode_idx)
        if self.btn_rank.handle_event(event):
            self.app.show_ranking()

    def draw(self, surf):
        surf.fill(BG)
        # Titolo
        draw_text(surf, "🎮 PIATTAFORMA MINIGIOCHI", self.app.font_lg, ACCENT,
                  W//2, 60, center=True)
        draw_text(surf, "Scegli il gioco e la modalità", self.app.font_sm, GRAY,
                  W//2, 110, center=True)
        # Intestazioni colonne
        draw_text(surf, "GIOCHI", self.app.font_md, ACCENT, 60, 160)
        draw_text(surf, "MODALITÀ", self.app.font_md, ACCENT2, 400, 160)
        # Bottoni giochi
        for i, btn in enumerate(self.game_buttons):
            btn.color = GREEN if i == self.selected_game_idx else PANEL
            btn.text_color = DARK if i == self.selected_game_idx else ACCENT
            btn.draw(surf)
        # Bottoni modalità
        for i, btn in enumerate(self.mode_buttons):
            btn.color = ACCENT2 if i == self.selected_mode_idx else PANEL
            btn.text_color = DARK if i == self.selected_mode_idx else ACCENT2
            btn.draw(surf)
        # Orologio
        draw_text(surf, self.app.clock_str, self.app.font_sm, GRAY, W-180, 20)
        self.btn_play.draw(surf)
        self.btn_rank.draw(surf)


class RankingScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.btn_back = Button((20, 20, 120, 40), "← Indietro",
                               app.font_sm, PANEL, ACCENT)
        self.scroll = 0

    def handle_event(self, event):
        if self.btn_back.handle_event(event):
            self.app.show_menu()
        if event.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, self.scroll - event.y)

    def draw(self, surf):
        surf.fill(BG)
        self.btn_back.draw(surf)
        draw_text(surf, "🏆 CLASSIFICA GENERALE", self.app.font_lg, ACCENT2,
                  W//2, 70, center=True)
        entries = self.app.classifica.get_classifica()
        headers = ["#", "Nome", "V", "P", "S", "Punti", "Gioco"]
        col_x   = [60, 120, 330, 380, 430, 490, 580]
        y0 = 130
        # Header
        for i, h in enumerate(headers):
            draw_text(surf, h, self.app.font_sm, ACCENT, col_x[i], y0)
        pygame.draw.line(surf, GRAY, (50, y0+28), (780, y0+28), 1)
        # Righe
        visible_start = self.scroll
        for rank, entry in enumerate(entries[visible_start:visible_start+16], visible_start+1):
            y = y0 + 40 + (rank - visible_start - 1) * 36
            row_col = CELL_BG if rank % 2 == 0 else BG
            pygame.draw.rect(surf, row_col, (50, y-4, 740, 32), border_radius=6)
            medal = {1:"🥇", 2:"🥈", 3:"🥉"}.get(rank, str(rank))
            data = [medal, entry.nome, str(entry.vittorie), str(entry.pareggi),
                    str(entry.sconfitte), str(entry.punteggio), entry.gioco_preferito]
            for i, d in enumerate(data):
                color = YELLOW if rank <= 3 else WHITE
                draw_text(surf, d, self.app.font_sm, color, col_x[i], y)


class NavalePlacementChoiceScreen(Screen):
    """Chiede se il/i giocatore/i umano/i vuole/vogliono piazzare le navi manualmente."""

    def __init__(self, app, game, manager, player1, player2):
        super().__init__(app)
        self.game = game
        self.manager = manager
        self.p1 = player1
        self.p2 = player2
        cx = 512
        self.btn_manual = Button((cx-220, 340, 200, 56), "🖊  Manuale", app.font_md, ACCENT, DARK)
        self.btn_random = Button((cx+20,  340, 200, 56), "🎲  Casuale", app.font_md, ACCENT2, DARK)
        self.btn_back   = Button((20, 20, 120, 40), "← Menu", app.font_sm, PANEL, ACCENT)

    def handle_event(self, event):
        if self.btn_back.handle_event(event):
            self.app.show_menu()
        if self.btn_manual.handle_event(event):
            # Resetta le griglie e va alla schermata di piazzamento
            self.game.reset_for_manual_placement()
            # La CPU ha già le navi piazzate casualmente, le riposizioniamo
            from players.player import ComputerPlayer
            if isinstance(self.p2, ComputerPlayer):
                self.game._place_ships_random(2)
            if isinstance(self.p1, ComputerPlayer):
                self.game._place_ships_random(1)
            self.app._current_screen = ShipPlacementScreen(
                self.app, self.game, self.manager, self.p1, self.p2
            )
        if self.btn_random.handle_event(event):
            # Navi già piazzate casualmente nell'__init__ di BattagliaNavale
            self.app._current_screen = GameScreen(
                self.app, self.game, self.manager, self.p1, self.p2
            )

    def draw(self, surf):
        surf.fill(BG)
        self.btn_back.draw(surf)
        draw_text(surf, "⚓ BATTAGLIA NAVALE", self.app.font_lg, ACCENT, 512, 100, center=True)
        draw_text(surf, "Navi: 1×3 celle  +  2×2 celle  =  7 celle totali",
                  self.app.font_sm, GRAY, 512, 160, center=True)
        draw_text(surf, "Come vuoi posizionare le navi?",
                  self.app.font_md, WHITE, 512, 260, center=True)
        self.btn_manual.draw(surf)
        self.btn_random.draw(surf)
        draw_text(surf, "Manuale: clicca la griglia per piazzare le navi",
                  self.app.font_sm, GRAY, 512, 420, center=True)
        draw_text(surf, "Casuale: le navi vengono piazzate automaticamente",
                  self.app.font_sm, GRAY, 512, 450, center=True)


class ShipPlacementScreen(Screen):
    """
    Schermata per il posizionamento manuale delle navi nella Battaglia Navale.
    Navi da piazzare: 1x3, 2x2 (totale 7 celle).
    Il giocatore clicca le celle; la direzione alterna H/V con il tasto R.
    Prima il G1 piazza, poi il G2 (o solo G1 in PVC/CVC).
    """

    SHIPS = [3, 2, 2]   # lunghezze navi da piazzare
    CS = 80              # cell size

    def __init__(self, app, game, manager, player1, player2):
        super().__init__(app)
        self.game = game
        self.manager = manager
        self.p1 = player1
        self.p2 = player2

        # Stato posizionamento
        self._placing_player = 1          # chi sta piazzando ora
        self._ship_idx = 0                # indice della nave corrente in SHIPS
        self._horizontal = True           # orientamento corrente
        self._hover_cells = []            # celle evidenziate al passaggio del mouse
        self._placed_cells = {1: [], 2: []}  # celle già piazzate per giocatore
        self._ship_count = {1: 0, 2: 0}     # navi piazzate per giocatore

        # Determina quanti giocatori devono piazzare manualmente
        from players.player import HumanPlayer
        self._human_players = []
        if isinstance(player1, HumanPlayer):
            self._human_players.append(1)
        if isinstance(player2, HumanPlayer):
            self._human_players.append(2)

        # Offset griglia
        self._ox = (1024 - self.CS * self.game.SIZE) // 2
        self._oy = 180

        self.btn_random = Button((700, 30, 180, 44), "🎲 Casuale", app.font_sm, ACCENT2, DARK)
        self.btn_rotate = Button((700, 84, 180, 44), "↺ Ruota (R)", app.font_sm, PANEL, ACCENT)
        self.message = ""

        # Se nessun umano → va direttamente al gioco
        if not self._human_players:
            self._start_game()
        else:
            self._placing_player = self._human_players[0]
            self._reset_for_player(self._placing_player)

    def _reset_for_player(self, player: int):
        """Prepara il tabellone vuoto per un giocatore."""
        self.game.boards[player] = [[0] * self.game.SIZE for _ in range(self.game.SIZE)]
        self.game.ship_cells[player] = set()
        self._placed_cells[player] = []
        self._ship_idx = 0
        self._horizontal = True
        self._hover_cells = []

    def _current_ship_len(self):
        return self.SHIPS[self._ship_idx] if self._ship_idx < len(self.SHIPS) else 0

    def _cells_for(self, row, col):
        """Restituisce le celle che occuperebbe la nave corrente a partire da (row, col)."""
        L = self._current_ship_len()
        if self._horizontal:
            return [(row, col + i) for i in range(L)]
        else:
            return [(row + i, col) for i in range(L)]

    def _can_place(self, cells):
        p = self._placing_player
        for r, c in cells:
            if not (0 <= r < self.game.SIZE and 0 <= c < self.game.SIZE):
                return False
            if self.game.boards[p][r][c] != 0:
                return False
        return True

    def _place(self, cells):
        p = self._placing_player
        for r, c in cells:
            self.game.boards[p][r][c] = 1
            self.game.ship_cells[p].add((r, c))
            self._placed_cells[p].append((r, c))
        self._ship_count[p] += 1
        self._ship_idx += 1

    def _place_random_for(self, player: int):
        """Piazza le navi rimanenti casualmente per un giocatore."""
        self.game._place_ships_random(player)
        self._placed_cells[player] = list(self.game.ship_cells[player])
        self._ship_idx = len(self.SHIPS)

    def _next_player_or_start(self):
        """Passa al prossimo umano che deve piazzare, o avvia il gioco."""
        idx = self._human_players.index(self._placing_player)
        if idx + 1 < len(self._human_players):
            self._placing_player = self._human_players[idx + 1]
            self._ship_idx = 0
            self._horizontal = True
            self._hover_cells = []
            # Le navi del CPU che non piazza vengono già messe nell'__init__ di BattagliaNavale
        else:
            self._start_game()

    def _start_game(self):
        """Avvia effettivamente la partita."""
        self.app._current_screen = GameScreen(
            self.app, self.game, self.manager, self.p1, self.p2
        )

    def handle_event(self, event):
        from players.player import HumanPlayer

        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            self._horizontal = not self._horizontal

        if self.btn_rotate.handle_event(event):
            self._horizontal = not self._horizontal

        if self.btn_random.handle_event(event):
            self._place_random_for(self._placing_player)
            # Anche il secondo giocatore CPU ha già le navi dal costruttore
            self._next_player_or_start()
            return

        if event.type == pygame.MOUSEMOTION:
            pos = event.pos
            row, col = self._pixel_to_cell(pos)
            if row is not None and self._ship_idx < len(self.SHIPS):
                self._hover_cells = self._cells_for(row, col)
            else:
                self._hover_cells = []

        if event.type == pygame.MOUSEBUTTONDOWN and self._ship_idx < len(self.SHIPS):
            row, col = self._pixel_to_cell(event.pos)
            if row is not None:
                cells = self._cells_for(row, col)
                if self._can_place(cells):
                    self._place(cells)
                    self._hover_cells = []
                    if self._ship_idx >= len(self.SHIPS):
                        # Tutte le navi di questo giocatore piazzate
                        self._next_player_or_start()

    def _pixel_to_cell(self, pos):
        x, y = pos[0] - self._ox, pos[1] - self._oy
        col, row = x // self.CS, y // self.CS
        if 0 <= row < self.game.SIZE and 0 <= col < self.game.SIZE:
            return row, col
        return None, None

    def draw(self, surf):
        surf.fill(BG)
        ox, oy = self._ox, self._oy
        cs = self.CS
        p = self._placing_player

        # Titolo
        draw_text(surf, "⚓ BATTAGLIA NAVALE – Posiziona le navi",
                  self.app.font_lg, ACCENT, 512, 50, center=True)

        # Nome giocatore corrente
        pname = self.p1.name if p == 1 else self.p2.name
        draw_text(surf, f"Turno di: {pname}", self.app.font_md, ACCENT2, 512, 100, center=True)

        # Info navi da piazzare
        if self._ship_idx < len(self.SHIPS):
            L = self._current_ship_len()
            orient = "Orizzontale" if self._horizontal else "Verticale"
            remaining = len(self.SHIPS) - self._ship_idx
            draw_text(surf, f"Nave {self._ship_idx+1}/{len(self.SHIPS)} – lunghezza {L} – {orient}  |  Premi R per ruotare",
                      self.app.font_sm, GRAY, 512, 140, center=True)
        else:
            draw_text(surf, "✅ Tutte le navi piazzate!", self.app.font_sm, GREEN, 512, 140, center=True)

        # Griglia
        for r in range(self.game.SIZE):
            for c in range(self.game.SIZE):
                rect = (ox + c*cs + 3, oy + r*cs + 3, cs-6, cs-6)
                val = self.game.boards[p][r][c]

                if (r, c) in self._hover_cells:
                    can = self._can_place(self._hover_cells)
                    col_cell = GREEN if can else RED
                elif val == 1:
                    col_cell = ACCENT
                else:
                    col_cell = CELL_BG

                draw_rounded_rect(surf, col_cell, rect, 8)

        # Legenda mini navi
        legend_x = ox + self.game.SIZE * cs + 30
        draw_text(surf, "Navi:", self.app.font_sm, WHITE, legend_x, oy)
        for i, L in enumerate(self.SHIPS):
            color = GREEN if i < self._ship_idx else (ACCENT if i == self._ship_idx else GRAY)
            check = "✓" if i < self._ship_idx else ("▶" if i == self._ship_idx else "○")
            draw_text(surf, f"{check} Nave {i+1}: {'█'*L}  ({L} celle)", self.app.font_sm, color, legend_x, oy + 30 + i*36)

        self.btn_random.draw(surf)
        self.btn_rotate.draw(surf)


class GameScreen(Screen):
    """Schermata generica di gioco – adattiva in base al tipo di gioco."""

    def __init__(self, app, game: 'BaseGame', manager: GameManager,
                 player1, player2):
        super().__init__(app)
        self.game = game
        self.manager = manager
        self.p1 = player1
        self.p2 = player2
        self.message = ""
        self.message_color = WHITE
        self.btn_back = Button((20, 20, 120, 40), "← Menu",
                               app.font_sm, PANEL, ACCENT)
        self.btn_restart = Button((160, 20, 130, 40), "↺ Rivincita",
                                  app.font_sm, PANEL, ACCENT2)
        self._cell_size = 80
        self._board_offset = (350, 150)
        self._setup_manager_callbacks()
        self.manager.start()

    def _setup_manager_callbacks(self):
        def on_update(g):
            pass  # ridisegna al prossimo frame

        def on_over(result, g):
            names = {GameResult.PLAYER1_WIN: self.p1.name,
                     GameResult.PLAYER2_WIN: self.p2.name,
                     GameResult.DRAW: None}
            winner = names.get(result)
            if winner:
                self.message = f"🏆 {winner} ha vinto!"
                self.message_color = GREEN
            else:
                self.message = "Pareggio!"
                self.message_color = YELLOW

        def on_player(pnum):
            self.message = f"Turno: {self.game.get_current_player_name()}"
            self.message_color = ACCENT if pnum == 1 else ACCENT2

        self.manager.on_board_update = on_update
        self.manager.on_game_over = on_over
        self.manager.on_player_change = on_player

    def handle_event(self, event):
        if self.btn_back.handle_event(event):
            self.manager.stop()
            self.app.show_menu()
            return
        if self.btn_restart.handle_event(event):
            self.manager.stop()
            self.app.restart_game()
            return
        # Click sulla griglia (per giochi su griglia)
        if event.type == pygame.MOUSEBUTTONDOWN and not self.game.is_game_over():
            from players.player import HumanPlayer
            pnum = self.game.current_player
            # Manda la mossa solo se il giocatore corrente è umano
            if isinstance(self.manager.players[pnum], HumanPlayer):
                move = self._pixel_to_move(event.pos)
                if move is not None:
                    self.manager.set_human_move(pnum, move)

    def _pixel_to_move(self, pos):
        ox, oy = self._board_offset
        cs = self._cell_size
        x, y = pos[0] - ox, pos[1] - oy
        if isinstance(self.game, Tris):
            col, row = x // cs, y // cs
            if 0 <= row < 3 and 0 <= col < 3:
                return (row, col)
        elif isinstance(self.game, Forza4):
            col = x // cs
            if 0 <= col < self.game.COLS:
                return col
        elif isinstance(self.game, BattagliaNavale):
            # Il giocatore attacca la griglia DESTRA
            ox2, oy2 = self._NV_OX2, self._NV_OY2
            cs = self._NV_CS
            x2, y2 = pos[0] - ox2, pos[1] - oy2
            col, row = x2 // cs, y2 // cs
            if 0 <= row < self.game.SIZE and 0 <= col < self.game.SIZE:
                return (row, col)
        return None

    def draw(self, surf):
        surf.fill(BG)
        self.btn_back.draw(surf)
        self.btn_restart.draw(surf)
        # Titolo
        draw_text(surf, self.game.name, self.app.font_lg, ACCENT, W//2, 70, center=True)
        draw_text(surf, self.game.mode.value, self.app.font_sm, GRAY, W//2, 110, center=True)
        # Messaggio
        draw_text(surf, self.message, self.app.font_md, self.message_color,
                  W//2, H - 60, center=True)
        # Disegna la board specifica
        if isinstance(self.game, Tris):
            self._draw_tris(surf)
        elif isinstance(self.game, Forza4):
            self._draw_forza4(surf)
        elif isinstance(self.game, BattagliaNavale):
            self._draw_navale(surf)
        else:
            self._draw_probabilita(surf)
        # Info giocatori
        self._draw_player_info(surf)

    def _draw_tris(self, surf):
        ox, oy = self._board_offset
        cs = self._cell_size
        colors = {1: RED, 2: ACCENT}
        for r in range(3):
            for c in range(3):
                rect = (ox + c*cs + 4, oy + r*cs + 4, cs - 8, cs - 8)
                draw_rounded_rect(surf, CELL_BG, rect, 8)
                sym = self.game.get_symbol(r, c)
                if sym != ".":
                    v = self.game.board[r][c]
                    draw_text(surf, sym, self.app.font_xl, colors[v],
                              ox + c*cs + cs//2, oy + r*cs + cs//2, center=True)

    def _draw_forza4(self, surf):
        ox, oy = 200, 150
        cs = 64
        colors = {0: CELL_BG, 1: RED, 2: YELLOW}
        for r in range(self.game.ROWS):
            for c in range(self.game.COLS):
                cx = ox + c*cs + cs//2
                cy = oy + r*cs + cs//2
                pygame.draw.circle(surf, PANEL, (cx, cy), cs//2 - 4)
                pygame.draw.circle(surf, colors[self.game.board[r][c]], (cx, cy), cs//2 - 8)

    # Costanti layout battaglia navale (usate anche da _pixel_to_move)
    _NV_CS  = 70   # cell size
    _NV_OX1, _NV_OY1 = 30, 170   # griglia propria (sinistra)
    _NV_OX2, _NV_OY2 = 540, 170  # griglia attacco (destra)

    def _draw_navale(self, surf):
        cs = self._NV_CS
        ox1, oy1 = self._NV_OX1, self._NV_OY1
        ox2, oy2 = self._NV_OX2, self._NV_OY2
        cur  = self.game.current_player          # chi deve attaccare
        own  = cur                               # griglia propria = quella del giocatore corrente
        enemy = 2 if cur == 1 else 1             # griglia da attaccare

        cur_name  = self.p1.name if cur == 1 else self.p2.name
        enemy_name = self.p2.name if cur == 1 else self.p1.name

        # ── Griglia propria (sinistra) ──────────────────────────────
        draw_text(surf, f"Le tue navi ({cur_name})",
                  self.app.font_sm, ACCENT, ox1, oy1 - 28)
        for r in range(self.game.SIZE):
            for c in range(self.game.SIZE):
                rect = (ox1 + c*cs + 2, oy1 + r*cs + 2, cs-4, cs-4)
                val = self.game.boards[own][r][c]
                # 0=vuoto, 1=nave, HIT=colpita dal nemico
                if (r, c) in self.game.ship_cells[own] and \
                        self.game.views[enemy][r][c] == self.game.HIT:
                    col = RED          # propria nave colpita dal nemico
                elif val == self.game.SHIP:
                    col = GRAY         # nave intatta
                else:
                    col = CELL_BG
                draw_rounded_rect(surf, col, rect, 6)

        # ── Griglia attacco (destra) ────────────────────────────────
        draw_text(surf, f"Attacca {enemy_name}  ← clicca qui",
                  self.app.font_sm, ACCENT2, ox2, oy2 - 28)

        mouse_pos = pygame.mouse.get_pos()
        mx, my = mouse_pos[0] - ox2, mouse_pos[1] - oy2
        hover_c, hover_r = mx // cs, my // cs

        for r in range(self.game.SIZE):
            for c in range(self.game.SIZE):
                rect = (ox2 + c*cs + 2, oy2 + r*cs + 2, cs-4, cs-4)
                val = self.game.views[cur][r][c]   # attacchi FATTI dal giocatore corrente
                if val == self.game.HIT:
                    col = RED
                elif val == self.game.MISS:
                    col = ACCENT      # azzurro = acqua mancata
                else:
                    # hover solo se cella libera e partita in corso
                    is_hover = (r == hover_r and c == hover_c and
                                not self.game.is_game_over())
                    col = HOVER if is_hover else CELL_BG
                draw_rounded_rect(surf, col, rect, 6)

        # Legenda
        lx = ox2 + self.game.SIZE * cs + 15
        draw_text(surf, "Legenda:", self.app.font_sm, WHITE, lx, oy2)
        pygame.draw.rect(surf, RED,      (lx, oy2+28, 18, 18), border_radius=4)
        draw_text(surf, "= colpito", self.app.font_sm, WHITE, lx+24, oy2+28)
        pygame.draw.rect(surf, ACCENT,   (lx, oy2+52, 18, 18), border_radius=4)
        draw_text(surf, "= mancato", self.app.font_sm, WHITE, lx+24, oy2+52)
        pygame.draw.rect(surf, GRAY,     (lx, oy2+76, 18, 18), border_radius=4)
        draw_text(surf, "= tua nave", self.app.font_sm, WHITE, lx+24, oy2+76)
        # Contatore colpi
        hits_done = self.game.hits[cur]
        draw_text(surf, f"Colpi a segno: {hits_done}/{self.game.total_ship_cells}",
                  self.app.font_sm, YELLOW, lx, oy2 + 120)

    def _draw_probabilita(self, surf):
        """Vista generica per i giochi di probabilità."""
        state = self.game.get_board_state()
        y = 200
        if isinstance(self.game, SommaDadi):
            labels = ["Scommessa G1", "Scommessa G2", "Dadi", "Somma reale"]
        elif isinstance(self.game, IndovinaNumero):
            labels = ["Scelta G1", "Scelta G2", "Numero segreto"]
        elif isinstance(self.game, Tombola):
            state_dict = state
            draw_text(surf, f"Schedina {self.p1.name}: {state_dict['cards'][1]}", self.app.font_sm, ACCENT, 100, y)
            draw_text(surf, f"Schedina {self.p2.name}: {state_dict['cards'][2]}", self.app.font_sm, ACCENT2, 100, y+40)
            draw_text(surf, f"Estratti: {state_dict['extracted']}", self.app.font_sm, WHITE, 100, y+80)
            draw_text(surf, f"Punteggi: {self.p1.name}={state_dict['scores'][1]}  {self.p2.name}={state_dict['scores'][2]}", self.app.font_sm, YELLOW, 100, y+120)
            btn = Button((100, y+180, 200, 46), "▶ Estrai", self.app.font_md, GREEN, DARK)
            btn.draw(surf)
            return
        else:
            labels = []
        for i, (label, val) in enumerate(zip(labels, state)):
            draw_text(surf, f"{label}: {val}", self.app.font_sm, WHITE, 100, y + i*50)

    def _draw_player_info(self, surf):
        """Pannello laterale con info giocatori."""
        for i, (p, col) in enumerate([(self.p1, ACCENT), (self.p2, ACCENT2)]):
            y = 200 + i * 120
            draw_rounded_rect(surf, PANEL, (W-220, y, 200, 100), 10)
            draw_text(surf, f"P{i+1}: {p.name}", self.app.font_sm, col, W-210, y+10)
            entry = self.app.classifica.get_giocatore(p.name)
            if entry:
                draw_text(surf, f"V:{entry.vittorie} P:{entry.pareggi} S:{entry.sconfitte}",
                          self.app.font_sm, WHITE, W-210, y+35)
                draw_text(surf, f"Punti: {entry.punteggio}", self.app.font_sm, YELLOW,
                          W-210, y+60)


# ── App Principale ─────────────────────────────────────────────────────────────
class App:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("🎮 Piattaforma Minigiochi")
        self.fps_clock = pygame.time.Clock()

        # Font
        self.font_xl = pygame.font.SysFont("segoeui", 56, bold=True)
        self.font_lg = pygame.font.SysFont("segoeui", 36, bold=True)
        self.font_md = pygame.font.SysFont("segoeui", 22, bold=True)
        self.font_sm = pygame.font.SysFont("segoeui", 18)

        self.classifica = Classifica("classifica.csv")
        self.clock_str = datetime.now().strftime("%H:%M:%S")
        self._sys_clock = SystemClock(self._update_clock)
        self._sys_clock.start()

        self._last_game_idx = 0
        self._last_mode_idx = 0
        self._current_screen: Screen = MenuScreen(self)

    def _update_clock(self, t):
        self.clock_str = t

    def show_menu(self):
        self._current_screen = MenuScreen(self)

    def show_ranking(self):
        self._current_screen = RankingScreen(self)

    def start_game(self, game_idx: int, mode_idx: int):
        self._last_game_idx = game_idx
        self._last_mode_idx = mode_idx
        game_cls = GAME_LIST[game_idx][1]
        mode = MODE_LIST[mode_idx][1]

        if mode == GameMode.PVP:
            p1 = HumanPlayer("Giocatore 1")
            p2 = HumanPlayer("Giocatore 2")
        elif mode == GameMode.PVC:
            p1 = HumanPlayer("Giocatore")
            p2 = ComputerPlayer("CPU")
        else:
            p1 = ComputerPlayer("CPU-A")
            p2 = ComputerPlayer("CPU-B")

        for p in [p1, p2]:
            self.classifica.registra_giocatore(p.name)

        game = game_cls(p1.name, p2.name, mode)
        manager = GameManager(game, p1, p2, self.classifica)

        # Per la Battaglia Navale mostra prima la scelta posizionamento
        if game_cls is BattagliaNavale:
            self._current_screen = NavalePlacementChoiceScreen(
                self, game, manager, p1, p2
            )
        else:
            self._current_screen = GameScreen(self, game, manager, p1, p2)

    def restart_game(self):
        self.start_game(self._last_game_idx, self._last_mode_idx)

    def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._sys_clock.stop()
                    self.classifica.salva()
                    pygame.quit()
                    sys.exit()
                self._current_screen.handle_event(event)

            self._current_screen.update()
            self._current_screen.draw(self.screen)
            pygame.display.flip()
            self.fps_clock.tick(FPS)


if __name__ == "__main__":
    App().run()