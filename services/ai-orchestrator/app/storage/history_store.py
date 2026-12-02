import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple


class StrategyHistoryStore:
    """SQLite-backed store for tracking strategy PQS outcomes and failure reasons."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self.conn = sqlite3.connect(str(db_path))
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS strategy_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                strategy_name TEXT NOT NULL,
                pqs_total REAL NOT NULL,
                failure_reason TEXT
            )
            """
        )
        self.conn.commit()

    def record(
        self,
        task_id: str,
        strategy_name: str,
        pqs_total: float,
        failure_reason: Optional[str] = None,
    ) -> None:
        self.conn.execute(
            "INSERT INTO strategy_runs (task_id, strategy_name, pqs_total, failure_reason) VALUES (?, ?, ?, ?)",
            (task_id, strategy_name, pqs_total, failure_reason),
        )
        self.conn.commit()

    def best_strategy(self) -> Optional[Tuple[str, float]]:
        cur = self.conn.execute(
            "SELECT strategy_name, AVG(pqs_total) as avg_pqs FROM strategy_runs GROUP BY strategy_name ORDER BY avg_pqs DESC LIMIT 1"
        )
        row = cur.fetchone()
        return (row[0], float(row[1])) if row else None

    def list_runs(self) -> List[Tuple[str, str, float, Optional[str]]]:
        cur = self.conn.execute(
            "SELECT task_id, strategy_name, pqs_total, failure_reason FROM strategy_runs ORDER BY id ASC"
        )
        return list(cur.fetchall())

    def close(self) -> None:
        self.conn.close()
