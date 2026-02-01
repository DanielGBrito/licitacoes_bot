from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from typing import Iterable

class StateStore:
    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS sent_items (
                    numero_controle_pncp TEXT PRIMARY KEY,
                    sent_at TEXT NOT NULL
                )
                """
            )

    def already_sent(self, numero_controle_pncp: str) -> bool:
        with self._connect() as con:
            cur = con.execute(
                "SELECT 1 FROM sent_items WHERE numero_controle_pncp = ? LIMIT 1",
                (numero_controle_pncp,),
            )
            return cur.fetchone() is not None

    def mark_sent_many(self, numeros: Iterable[str]) -> None:
        now = datetime.utcnow().isoformat()
        with self._connect() as con:
            con.executemany(
                "INSERT OR IGNORE INTO sent_items (numero_controle_pncp, sent_at) VALUES (?, ?)",
                [(n, now) for n in numeros],
            )
