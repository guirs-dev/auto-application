import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "db"
DB_DIR.mkdir(exist_ok=True)
DB_PATH = DB_DIR / "vagas.db"


def inicializar_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vagas_processadas (
                id TEXT PRIMARY KEY,
                fonte TEXT,
                titulo TEXT,
                nota INTEGER,
                compativel INTEGER,
                data_processamento TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def vaga_ja_processada(vaga_id: str) -> bool:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT 1 FROM vagas_processadas WHERE id = ?", (vaga_id,))
        return cur.fetchone() is not None


def registrar_vaga(vaga: dict, nota: int, compativel: bool):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO vagas_processadas (id, fonte, titulo, nota, compativel)
            VALUES (?, ?, ?, ?, ?)
            """,
            (vaga["id"], vaga.get("fonte", ""), vaga.get("titulo", ""), nota, int(compativel)),
        )