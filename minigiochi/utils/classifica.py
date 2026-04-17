"""
utils/classifica.py
Gestione della classifica generale con:
- Persistenza CSV
- Sincronizzazione thread-safe
- Validazione con espressioni regolari
"""

import csv
import re
import threading
import os
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import List, Optional


# Regex per validare nomi giocatori (lettere, numeri, underscore, trattino, 3-20 char)
NOME_PATTERN = re.compile(r'^[A-Za-z0-9_\-]{3,20}$')
# Regex per validare righe CSV della classifica
ROW_PATTERN = re.compile(
    r'^[A-Za-z0-9_\-]{3,20},'       # nome
    r'\d+,'                           # vittorie
    r'\d+,'                           # pareggi
    r'\d+,'                           # sconfitte
    r'\d+,'                           # punteggio
    r'[A-Za-z0-9_ àèéìòù]+,'        # gioco preferito
    r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$'  # data
)


@dataclass
class EntryClassifica:
    nome: str
    vittorie: int = 0
    pareggi: int = 0
    sconfitte: int = 0
    punteggio: int = 0
    gioco_preferito: str = ""
    ultimo_aggiornamento: str = field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    def aggiorna(self, vittoria: bool = False, pareggio: bool = False,
                 gioco: str = ""):
        if vittoria:
            self.vittorie += 1
            self.punteggio += 3
        elif pareggio:
            self.pareggi += 1
            self.punteggio += 1
        else:
            self.sconfitte += 1
        if gioco:
            self.gioco_preferito = gioco
        self.ultimo_aggiornamento = datetime.now().strftime("%Y-%m-%d %H:%M:%S")


FIELDNAMES = ["nome", "vittorie", "pareggi", "sconfitte",
              "punteggio", "gioco_preferito", "ultimo_aggiornamento"]


class Classifica:
    """Classifica thread-safe con persistenza CSV."""

    def __init__(self, filepath: str = "classifica.csv"):
        self.filepath = filepath
        self._lock = threading.RLock()
        self._entries: dict[str, EntryClassifica] = {}
        self._carica()

    # ── I/O ────────────────────────────────────────────
    def _carica(self):
        """Carica la classifica dal file CSV, validando ogni riga."""
        if not os.path.exists(self.filepath):
            return
        with self._lock:
            with open(self.filepath, newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Costruiamo la riga grezza per la regex (senza header)
                    raw = ",".join(row[k] for k in FIELDNAMES)
                    if not ROW_PATTERN.match(raw):
                        continue  # Riga corrotta, saltata
                    if not NOME_PATTERN.match(row["nome"]):
                        continue
                    entry = EntryClassifica(
                        nome=row["nome"],
                        vittorie=int(row["vittorie"]),
                        pareggi=int(row["pareggi"]),
                        sconfitte=int(row["sconfitte"]),
                        punteggio=int(row["punteggio"]),
                        gioco_preferito=row["gioco_preferito"],
                        ultimo_aggiornamento=row["ultimo_aggiornamento"],
                    )
                    self._entries[entry.nome] = entry

    def salva(self):
        """Salva la classifica su CSV (thread-safe)."""
        with self._lock:
            with open(self.filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
                writer.writeheader()
                for entry in sorted(self._entries.values(),
                                    key=lambda e: e.punteggio, reverse=True):
                    writer.writerow(asdict(entry))

    # ── CRUD ───────────────────────────────────────────
    def registra_giocatore(self, nome: str) -> bool:
        """Registra un nuovo giocatore se il nome è valido."""
        if not NOME_PATTERN.match(nome):
            return False
        with self._lock:
            if nome not in self._entries:
                self._entries[nome] = EntryClassifica(nome=nome)
                self.salva()
        return True

    def aggiorna_risultato(self, nome: str, vittoria: bool,
                           pareggio: bool, gioco: str):
        """Aggiorna il risultato di un giocatore (thread-safe)."""
        with self._lock:
            if nome not in self._entries:
                self.registra_giocatore(nome)
            self._entries[nome].aggiorna(vittoria, pareggio, gioco)
            self.salva()

    def get_classifica(self) -> List[EntryClassifica]:
        """Restituisce la classifica ordinata per punteggio."""
        with self._lock:
            return sorted(self._entries.values(),
                          key=lambda e: e.punteggio, reverse=True)

    def get_giocatore(self, nome: str) -> Optional[EntryClassifica]:
        with self._lock:
            return self._entries.get(nome)

    def top_n(self, n: int = 10) -> List[EntryClassifica]:
        return self.get_classifica()[:n]

    def valida_nome(self, nome: str) -> bool:
        """Valida il formato del nome con regex."""
        return bool(NOME_PATTERN.match(nome))

    def __len__(self):
        return len(self._entries)
