# -*- coding: utf-8 -*-
"""vis_leve.rastreio — identificador de origem e registro do 1%.

O contrato só vale se a venda for rastreável. Este módulo é a parte técnica
disso: põe um identificador no link, guarda o aceite e apura quanto é
devido por venda efetivada.

O QUE ELE NÃO FAZ
-----------------
Não faz chamada de rede e não consulta a plataforma de afiliado. Ele
registra o que o ADERENTE informa. A conferência contra a plataforma é
humana — e é assim de propósito: ler a API de vendas exigiria conta
aprovada em cada plataforma, que é exatamente o que o VIS promete não
exigir.

    from vis.rastreio import Rastreio
    r = Rastreio("vis.db")
    codigo = r.registrar_aderente("Fulano", "fulano@exemplo.com")
    link = r.marcar_link("https://hotmart.com/x", codigo)
    r.lancar_venda(codigo, 497.00, "PED-1", efetivada=True)
    r.apurar(codigo)   -> {"bruto": 497.0, "devido": 2.98, ...}
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone

PERCENTUAL = 0.01            # 1% do VALOR DA VENDA — cláusula 4.1
# Foi 0,60% por um engano meu ao ler a mensagem do Antonio. Ele corrigiu:
# 1% do valor da venda. "O barato ninguém sente" — R$ 5 numa venda de R$ 500.
# Incide sobre o valor BRUTO da venda, não sobre a comissão do afiliado.
PISO_REPASSE = 50.00         # cláusula 4.7
VERSAO_CONTRATO = "1.0"
PARAMETRO = "vis"            # o parâmetro que vai no link

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS aderentes (
    codigo        TEXT PRIMARY KEY,
    nome          TEXT NOT NULL,
    email         TEXT,
    criado_em     TEXT NOT NULL,
    contrato      TEXT NOT NULL,      -- versao aceita
    aceite_em     TEXT NOT NULL,      -- data e hora do aceite
    aceite_hash   TEXT NOT NULL       -- prova de integridade
);
CREATE TABLE IF NOT EXISTS vendas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    aderente      TEXT NOT NULL,
    valor_bruto   REAL NOT NULL,
    pedido        TEXT,
    efetivada     INTEGER NOT NULL DEFAULT 0,
    estornada     INTEGER NOT NULL DEFAULT 0,
    lancada_em    TEXT NOT NULL,
    FOREIGN KEY (aderente) REFERENCES aderentes(codigo)
);
CREATE INDEX IF NOT EXISTS ix_vendas_aderente ON vendas(aderente);
"""


def _agora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _hash_aceite(codigo, nome, email, versao, quando):
    """Prova de que ESTE aderente aceitou ESTA versão nesta data.

    Não é assinatura criptográfica: é uma impressão digital do registro,
    suficiente para provar integridade e data. Assinatura com validade
    jurídica plena exigiria certificado — ver Anexo B do contrato.
    """
    bruto = "|".join([codigo, nome or "", email or "", versao, quando])
    return hashlib.sha256(bruto.encode("utf-8")).hexdigest()


class Rastreio:
    def __init__(self, caminho="vis.db"):
        self._con = sqlite3.connect(caminho)
        self._con.row_factory = sqlite3.Row
        self._con.executescript(_ESQUEMA)
        self._con.commit()

    def fechar(self):
        self._con.close()

    # ---------------------------------------------------------- adesão
    def registrar_aderente(self, nome, email=""):
        """Registra o aceite do contrato e devolve o código do aderente.

        Só existe aderente com aceite registrado: é o que a cláusula 12
        exige. Não há caminho para usar o VIS sem passar por aqui.
        """
        if not (nome or "").strip():
            raise ValueError("nome do aderente e obrigatorio")
        quando = _agora()
        semente = "%s|%s|%s" % (nome, email, quando)
        codigo = hashlib.sha256(semente.encode()).hexdigest()[:10]
        self._con.execute(
            "INSERT INTO aderentes (codigo, nome, email, criado_em, contrato, "
            "aceite_em, aceite_hash) VALUES (?,?,?,?,?,?,?)",
            (codigo, nome.strip(), email.strip(), quando, VERSAO_CONTRATO,
             quando, _hash_aceite(codigo, nome, email, VERSAO_CONTRATO, quando)))
        self._con.commit()
        return codigo

    def aderente(self, codigo):
        linha = self._con.execute(
            "SELECT * FROM aderentes WHERE codigo = ?", (codigo,)).fetchone()
        return dict(linha) if linha else None

    # ---------------------------------------------------------- link
    def marcar_link(self, link, codigo):
        """Devolve o link com o identificador de origem.

        Preserva parâmetros que já existem (utm_*) e não duplica o nosso.
        """
        if not link:
            return link
        base, _, consulta = link.partition("?")
        pares = [p for p in consulta.split("&") if p and not p.startswith(PARAMETRO + "=")]
        pares.append("%s=%s" % (PARAMETRO, codigo))
        return base + "?" + "&".join(pares)

    # ---------------------------------------------------------- vendas
    def lancar_venda(self, codigo, valor_bruto, pedido="", efetivada=True,
                     estornada=False):
        """Registra uma venda. `efetivada` segue a cláusula 4.2.

        Só venda efetivada e não estornada entra na apuração. Lançar a
        venda antes da efetivação é permitido: ela fica registrada e não
        conta.
        """
        if not self.aderente(codigo):
            raise ValueError("aderente %s nao existe" % codigo)
        self._con.execute(
            "INSERT INTO vendas (aderente, valor_bruto, pedido, efetivada, "
            "estornada, lancada_em) VALUES (?,?,?,?,?,?)",
            (codigo, float(valor_bruto), pedido or "",
             1 if efetivada else 0, 1 if estornada else 0, _agora()))
        self._con.commit()
        return True

    def estornar(self, pedido, codigo):
        """Marca venda como estornada (cláusula 4.3 e 4.6)."""
        cur = self._con.execute(
            "UPDATE vendas SET estornada = 1 WHERE aderente = ? AND pedido = ?",
            (codigo, pedido))
        self._con.commit()
        return cur.rowcount

    def apurar(self, codigo):
        """Quanto é devido ao ADERENTE, e quanto à LICENCIANTE."""
        linhas = self._con.execute(
            "SELECT valor_bruto FROM vendas WHERE aderente = ? "
            "AND efetivada = 1 AND estornada = 0", (codigo,)).fetchall()
        bruto = round(sum(l["valor_bruto"] for l in linhas), 2)
        devido = round(bruto * PERCENTUAL, 2)   # 1% do bruto
        return {
            "aderente": codigo,
            "vendas": len(linhas),
            "bruto": bruto,
            "percentual": PERCENTUAL,
            "devido": devido,
            "piso": PISO_REPASSE,
            "libera_repasse": devido >= PISO_REPASSE,
            "apurado_em": _agora(),
        }

    def extrato(self, codigo):
        """Lista das vendas, para conferência (cláusula 5.4)."""
        linhas = self._con.execute(
            "SELECT * FROM vendas WHERE aderente = ? ORDER BY id DESC",
            (codigo,)).fetchall()
        return [dict(l) for l in linhas]
