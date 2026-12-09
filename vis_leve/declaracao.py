# -*- coding: utf-8 -*-
"""vis_leve.declaracao — a régua de honestidade do VIS, em código.

O contrato diz duas coisas que só valem se o sistema as praticar:
  (a) declaração toda semana, inclusive de valor zero;
  (b) duas semanas seguidas sem declarar → o painel é suspenso sozinho.

Este módulo é essa régua. Ele NÃO confia em memória de ninguém: recebe as
datas de declaração, calcula as semanas e devolve o estado. Quem chama
(uma rota, um cron, um painel) não precisa saber a regra.

CONTAGEM POR SEMANA ISO — e por que não é "7 dias"
--------------------------------------------------
Semana ISO começa na segunda-feira e termina no domingo. A regra do
contrato é "declarar até a segunda-feira seguinte". Contar semanas ISO,
e não blocos de 7 dias corridos, é o que impede o aderente de ficar
mudando a data para escapar do prazo: a semana tem número e fim fixos.

    from vis_leve.declaracao import Estado
    e = Estado("aderente.db")
    e.declarar("abc123", "2026-W49", 0.0)          # certidão negativa
    situacao = e.situacao("abc123")                # suspenso? vencido?
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta, timezone

from .rastreio import PERCENTUAL   # 1% — cláusula 4.1

# Duas semanas seguidas sem declaração: cláusula 5.6
SEMANAS_PARA_SUSPENDER = 2

# Multa e juros da cláusula 5.7
MULTA = 0.02          # 2% sobre o valor em atraso
JUROS_MES = 0.01      # 1% ao mês, pro rata die

# Valor mínimo presumido por categoria, quando o silêncio presume venda.
# Declarado no contrato (cláusula 5.5) e público, para não ser surpresa.
MINIMO_PRESUMIDO = {
    "padrao": 100.00,     # produto de entrada
    "servico": 300.00,
    "curso": 500.00,
    "alto": 2000.00,
}

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS declaracoes (
    aderente   TEXT NOT NULL,
    semana     TEXT NOT NULL,               -- ISO: 2026-W49
    valor      REAL NOT NULL DEFAULT 0,
    negativa   INTEGER NOT NULL DEFAULT 0,  -- 1 = declarou zero
    declarada_em TEXT NOT NULL,
    origem     TEXT NOT NULL DEFAULT 'painel', -- painel | manual | presuncao
    PRIMARY KEY (aderente, semana)
);
CREATE TABLE IF NOT EXISTS suspensoes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    aderente   TEXT NOT NULL,
    motivo     TEXT NOT NULL,
    semanas    TEXT NOT NULL,               -- as semanas em falta, separadas por vírgula
    criada_em  TEXT NOT NULL,
    resolvida_em TEXT,
    resolvida_por TEXT
);
CREATE INDEX IF NOT EXISTS ix_susp_aderente ON suspensoes(aderente);
"""


def agora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def semana_iso(d):
    """(ano, semana) de uma data, no padrão ISO."""
    ano, semana, _ = d.isocalendar()
    return ano, semana


def chave_semana(d):
    """'2026-W49'."""
    ano, semana = semana_iso(d)
    return "%d-W%02d" % (ano, semana)


def inicio_da_semana(d):
    """A segunda-feira da semana de `d`."""
    return d - timedelta(days=d.weekday())


def semana_anterior(chave):
    """A chave da semana anterior a '2026-W49'."""
    ano, sem = chave.split("-W")
    ano, sem = int(ano), int(sem)
    if sem > 1:
        return "%d-W%02d" % (ano, sem - 1)
    # volta para a última semana do ano anterior
    anterior = date(ano - 1, 12, 28)          # 28/dez está sempre na última semana ISO
    return chave_semana(anterior)


def semanas_em_falta(declaradas, hoje, limite=SEMANAS_PARA_SUSPENDER):
    """As semanas EM ATRASO agora: só a janela do contrato.

    Duas decisões que o teste mostrou erradas na primeira versão:

    1. A janela é **só as últimas `limite` semanas**. Antes eu juntava
       toda semana faltante desde o começo do cadastro — e quem entrou
       semana passada já nascia suspenso por semanas anteriores à própria
       existência. Atraso antigo é dívida da cláusula 5.7, não motivo de
       suspensão daqui.

    2. A semana corrente NÃO conta: ela está em curso e o prazo dela é a
       próxima segunda. Contá-la suspenderia todo mundo na segunda de
       manhã, antes do prazo vencer.
    """
    atual = inicio_da_semana(hoje)
    declaradas = set(declaradas or [])
    falta = []
    for i in range(1, limite + 1):
        chave = chave_semana(atual - timedelta(weeks=i))
        if chave not in declaradas:
            falta.append(chave)
    return falta


def encargos(valor, desde, ate=None):
    """Multa de 2% + juros de 1% ao mês pro rata (cláusula 5.7)."""
    if valor <= 0:
        return {"valor": 0.0, "multa": 0.0, "juros": 0.0, "total": 0.0, "dias": 0}
    ate = ate or date.today()
    if isinstance(desde, str):
        desde = date.fromisoformat(desde)
    dias = max(0, (ate - desde).days)
    multa = round(valor * MULTA, 2)
    juros = round(valor * JUROS_MES * (dias / 30.0), 2)
    return {
        "valor": round(valor, 2),
        "multa": multa,
        "juros": juros,
        "total": round(valor + multa + juros, 2),
        "dias": dias,
    }


class Estado:
    """A situação de cada aderente, guardada em SQLite.

    Banco local de propósito: são poucos aderentes, os dados são do
    contrato e não de consumo, e SQLite não pede servidor — o mesmo
    critério do disco. Quando o VIS tiver centenas de aderentes, isto
    migra para o Postgres do site sem mudar a interface.
    """

    def __init__(self, caminho="vis_aderentes.db"):
        self._con = sqlite3.connect(caminho)
        self._con.row_factory = sqlite3.Row
        self._con.executescript(_ESQUEMA)
        self._con.commit()

    def fechar(self):
        self._con.close()

    # ------------------------------------------------------- declaração
    def declarar(self, aderente, valor, semana=None, origem="painel", quando=None):
        """Registra a declaração de uma semana. Valor zero é válido."""
        semana = semana or chave_semana(quando or date.today())
        valor = float(valor or 0)
        self._con.execute(
            "INSERT INTO declaracoes (aderente, semana, valor, negativa, "
            "declarada_em, origem) VALUES (?,?,?,?,?,?) "
            "ON CONFLICT(aderente, semana) DO UPDATE SET valor=excluded.valor, "
            "negativa=excluded.negativa, declarada_em=excluded.declarada_em, "
            "origem=excluded.origem",
            (aderente, semana, valor, 1 if valor == 0 else 0,
             quando or agora(), origem))
        self._con.commit()
        return {"aderente": aderente, "semana": semana, "valor": valor,
                "negativa": valor == 0}

    def declaracoes(self, aderente):
        linhas = self._con.execute(
            "SELECT * FROM declaracoes WHERE aderente = ? ORDER BY semana DESC",
            (aderente,)).fetchall()
        return [dict(l) for l in linhas]

    # -------------------------------------------------------- situação
    def situacao(self, aderente, hoje=None, categoria="padrao"):
        """Tudo que a rota e o painel precisam saber, em um dicionário."""
        hoje = hoje or date.today()
        declaradas = [d["semana"] for d in self.declaracoes(aderente)]
        falta = semanas_em_falta(declaradas, hoje)

        susp = self._con.execute(
            "SELECT * FROM suspensoes WHERE aderente = ? AND resolvida_em IS NULL "
            "ORDER BY id DESC LIMIT 1", (aderente,)).fetchone()

        presumido = 0.0
        if len(falta) >= SEMANAS_PARA_SUSPENDER:
            presumido = round(len(falta) * MINIMO_PRESUMIDO.get(categoria, 100.0) * PERCENTUAL, 2)

        proxima = inicio_da_semana(hoje) + timedelta(days=7)
        return {
            "aderente": aderente,
            "semana_atual": chave_semana(hoje),
            "prazo_proxima": proxima.isoformat(),
            "declaradas": declaradas[:8],
            "em_falta": falta,
            "semanas_em_falta": len(falta),
            "suspenso": bool(susp) or len(falta) >= SEMANAS_PARA_SUSPENDER,
            "motivo": (dict(susp)["motivo"] if susp else
                       ("%d semanas sem declaração: %s" % (len(falta), ", ".join(falta))
                        if len(falta) >= SEMANAS_PARA_SUSPENDER else "")),
            "valor_presumido_devido": presumido,
            "minimo_presumido": MINIMO_PRESUMIDO.get(categoria, 100.0),
        }

    # ------------------------------------------------------- suspensão
    def suspender(self, aderente, motivo, semanas=None):
        """Grava a suspensão. Idempotente: não duplica a aberta."""
        aberta = self._con.execute(
            "SELECT id FROM suspensoes WHERE aderente = ? AND resolvida_em IS NULL",
            (aderente,)).fetchone()
        if aberta:
            return {"ok": True, "ja_aberta": True, "id": aberta["id"]}
        cur = self._con.execute(
            "INSERT INTO suspensoes (aderente, motivo, semanas, criada_em) "
            "VALUES (?,?,?,?)",
            (aderente, motivo, ",".join(semanas or []), agora()))
        self._con.commit()
        return {"ok": True, "ja_aberta": False, "id": cur.lastrowid}

    def regularizar(self, aderente, por="sistema"):
        """Fecha a suspensão quando a declaração em falta é entregue."""
        cur = self._con.execute(
            "UPDATE suspensoes SET resolvida_em = ?, resolvida_por = ? "
            "WHERE aderente = ? AND resolvida_em IS NULL",
            (agora(), por, aderente))
        self._con.commit()
        return {"ok": True, "resolvidas": cur.rowcount}

    def verificar_e_suspender(self, aderente, hoje=None, categoria="padrao"):
        """A rotina que roda sozinha: confere e suspende se for o caso."""
        s = self.situacao(aderente, hoje=hoje, categoria=categoria)
        if s["semanas_em_falta"] >= SEMANAS_PARA_SUSPENDER:
            # situacao() já marca suspenso por regra; aqui é onde a
            # suspensão vira REGISTRO, com data e motivo, para o histórico
            r = self.suspender(aderente, s["motivo"], s["em_falta"])
            s["suspenso"] = True
            s["suspensao"] = r
        elif s["suspenso"]:
            # declarou tudo que devia: a suspensão em aberto cai
            self.regularizar(aderente, por="automatico")
            s["suspenso"] = False
            s["motivo"] = ""
        return s

    # -------------------------------------------------------- apuração
    def apurar_periodo(self, aderente, de_semana, ate_semana):
        """Soma o que foi declarado no intervalo, para o repasse mensal."""
        linhas = self._con.execute(
            "SELECT semana, valor, origem FROM declaracoes "
            "WHERE aderente = ? AND semana >= ? AND semana <= ? "
            "ORDER BY semana", (aderente, de_semana, ate_semana)).fetchall()
        bruto = round(sum(l["valor"] for l in linhas), 2)
        devido = round(bruto * PERCENTUAL, 2)
        return {
            "aderente": aderente,
            "de": de_semana,
            "ate": ate_semana,
            "semanas": [dict(l) for l in linhas],
            "bruto": bruto,
            "devido": devido,
        }

