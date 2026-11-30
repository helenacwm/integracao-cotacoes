"""Persistência em SQLite."""
import sqlite3
from contextlib import closing

SCHEMA = """
CREATE TABLE IF NOT EXISTS cotacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    par TEXT NOT NULL,
    nome TEXT NOT NULL,
    compra REAL NOT NULL,
    venda REAL NOT NULL,
    maxima REAL,
    minima REAL,
    spread REAL,
    variacao_pct REAL,
    cotado_em TEXT NOT NULL,
    UNIQUE (par, cotado_em)
);
"""


class CotacaoRepository:
    def __init__(self, caminho="cotacoes.db"):
        self.caminho = caminho
        with closing(self._conectar()) as con:
            con.executescript(SCHEMA)

    def _conectar(self):
        con = sqlite3.connect(self.caminho)
        con.row_factory = sqlite3.Row
        return con

    def salvar(self, registros):
        """Insere os registros ignorando duplicados (mesmo par e mesmo instante).

        Retorna quantos foram realmente inseridos.
        """
        inseridos = 0
        with closing(self._conectar()) as con:
            with con:  # transação: tudo ou nada
                for r in registros:
                    cur = con.execute(
                        """INSERT OR IGNORE INTO cotacoes
                           (par, nome, compra, venda, maxima, minima, spread, variacao_pct, cotado_em)
                           VALUES (:par, :nome, :compra, :venda, :maxima, :minima,
                                   :spread, :variacao_pct, :cotado_em)""",
                        r,
                    )
                    inseridos += cur.rowcount
        return inseridos

    def listar(self, par=None):
        sql = "SELECT * FROM cotacoes"
        params = ()
        if par:
            sql += " WHERE par = ?"
            params = (par,)
        sql += " ORDER BY cotado_em DESC, par"
        with closing(self._conectar()) as con:
            return [dict(l) for l in con.execute(sql, params).fetchall()]
