# -*- coding: utf-8 -*-
"""disco.codigos — códigos de resgate de uso único, em sqlite3 puro.

Portátil por desenho: só a biblioteca padrão. Não conhece produto, preço
nem numerologia. Serve a qualquer projeto que precise emitir um código e
garantir que ele só seja usado uma vez.

    from disco.codigos import Cofre
    cofre = Cofre("codigos.db")
    codigos = cofre.emitir([{"ref": "mapa-express", "qtd": 10}], pedido="P1")
    cofre.resgatar(codigos[0]["codigo"], email="cliente@exemplo.com")

CONTRATO
--------
Cofre(caminho_db)          abre (ou cria) o banco. Aceita ":memory:".
Cofre.emitir(itens, ...)   -> list[dict] com 1 código por unidade
Cofre.consultar(codigo)    -> dict|None, sem marcar uso
Cofre.resgatar(codigo)     -> {"ok": bool, "motivo": str, ...}
Cofre.contar()             -> {"total": n, "usados": n, "livres": n}

DECISÃO DE FORMATO (importa e não é óbvia)
------------------------------------------
O código tem 12 caracteres de alfabeto MISTO e DIFERE maiúscula de
minúscula — de propósito (mais entropia). Portanto NUNCA aplique .upper()
antes de consultar: isso destrói o código e todo resgate cai em
"não encontrado". Foi um defeito real no projeto de origem.

Excluímos os pares que se confundem na leitura (0/O, 1/l/I) e os que
quebram URL/HTML (& ? # / espaço aspas < >).
"""
from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime

COD_ALFABETO = (
    "ABCDEFGHJKLMNPQRSTUVWXYZ"      # maiúsculas (sem I, O)
    "abcdefghijkmnopqrstuvwxyz"     # minúsculas (sem l)
    "23456789"                      # números (sem 0, 1)
    "!@$%*+-_=:;.,~"                # símbolos seguros em URL e HTML
)
COD_TAMANHO = 12

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS codigos (
    codigo      TEXT PRIMARY KEY,
    ref         TEXT,
    pedido      TEXT,
    emitido_em  TEXT NOT NULL,
    usado       INTEGER NOT NULL DEFAULT 0,
    usado_em    TEXT,
    usado_por   TEXT
);
CREATE INDEX IF NOT EXISTS ix_codigos_ref ON codigos(ref);
CREATE INDEX IF NOT EXISTS ix_codigos_pedido ON codigos(pedido);
"""


def gerar_codigo():
    """12 caracteres do alfabeto misto."""
    return "".join(secrets.choice(COD_ALFABETO) for _ in range(COD_TAMANHO))


def normalizar(codigo):
    """Limpa as pontas. NÃO troca a caixa — ver DECISÃO DE FORMATO."""
    return (codigo or "").strip()


def codigo_valido(codigo):
    """Confere o formato sem tocar no banco."""
    c = normalizar(codigo)
    if len(c) != COD_TAMANHO:
        return False
    return all(ch in COD_ALFABETO for ch in c)


class Cofre:
    def __init__(self, caminho="codigos.db"):
        self.caminho = caminho
        self._con = sqlite3.connect(caminho)
        self._con.row_factory = sqlite3.Row
        self._con.executescript(_ESQUEMA)
        self._con.commit()

    def fechar(self):
        self._con.close()

    def emitir(self, itens, pedido="", email_comprador=""):
        """Um código por unidade. `itens` = [{"ref": ..., "qtd": n}, ...]."""
        agora = datetime.utcnow().isoformat()
        criados = []
        for item in itens or []:
            ref = (item.get("ref") or item.get("id") or "").strip()
            qtd = int(item.get("qtd") or 0)
            if not ref or qtd <= 0:
                continue
            for _ in range(qtd):
                for _tentativa in range(8):
                    cod = gerar_codigo()
                    try:
                        self._con.execute(
                            "INSERT INTO codigos (codigo, ref, pedido, emitido_em) "
                            "VALUES (?, ?, ?, ?)",
                            (cod, ref, pedido, agora))
                        criados.append({"codigo": cod, "ref": ref})
                        break
                    except sqlite3.IntegrityError:
                        continue      # colisão: tenta outro
        self._con.commit()
        return criados

    def consultar(self, codigo):
        """Devolve o código sem marcar uso. None se não existe."""
        cod = normalizar(codigo)
        linha = self._con.execute(
            "SELECT * FROM codigos WHERE codigo = ?", (cod,)).fetchone()
        if not linha:
            return None
        return {"codigo": linha["codigo"], "ref": linha["ref"],
                "pedido": linha["pedido"], "usado": bool(linha["usado"]),
                "usado_em": linha["usado_em"], "usado_por": linha["usado_por"]}

    def resgatar(self, codigo, email=""):
        """Resgata uma vez só. O UPDATE condicional evita corrida."""
        cod = normalizar(codigo)
        if not codigo_valido(cod):
            return {"ok": False, "motivo": "formato"}
        info = self.consultar(cod)
        if not info:
            return {"ok": False, "motivo": "nao_encontrado"}
        agora = datetime.utcnow().isoformat()
        cur = self._con.execute(
            "UPDATE codigos SET usado = 1, usado_em = ?, usado_por = ? "
            "WHERE codigo = ? AND usado = 0", (agora, email or None, cod))
        self._con.commit()
        if cur.rowcount == 0:
            return {"ok": False, "motivo": "ja_usado", "ref": info["ref"]}
        return {"ok": True, "motivo": "ok", "ref": info["ref"],
                "liberacao": "gerar"}

    def contar(self):
        total = self._con.execute("SELECT COUNT(*) c FROM codigos").fetchone()["c"]
        usados = self._con.execute(
            "SELECT COUNT(*) c FROM codigos WHERE usado = 1").fetchone()["c"]
        return {"total": total, "usados": usados, "livres": total - usados}
