# -*- coding: utf-8 -*-
"""Teste da rotação — roda em Python e confere a MESMA conta no JS.

    python3 testes/teste_rotacao.py

Sem pytest, sem dependência: só o módulo e o node (opcional, para a
paridade com o navegador).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from vis_leve import rotacao, textos  # noqa: E402

FALHAS = []


def checar(cond, msg):
    if not cond:
        FALHAS.append(msg)
        print("FALHA:", msg)


# 1. A época é segunda-feira.
checar(rotacao.EPOCA.weekday() == 0, "EPOCA nao e segunda-feira")

# 2. Cinco semanas seguidas cobrem os cinco arquétipos, sem repetir em sequência.
nichos = ["padrao", "fitness", "saude", "beleza", "financas", "dinheiro",
          "marketing", "tecnologia", "educacao", "idiomas", "casa", "pets",
          "", "NICHO-QUE-NAO-EXISTE"]
for nicho in nichos:
    vistos = [rotacao.arquetipo_da_semana(nicho, date(2026, 1, 5) + timedelta(weeks=i))
              for i in range(len(textos.ARQUETIPOS))]
    checar(len(set(vistos)) == len(textos.ARQUETIPOS),
           "nicho %r nao cobre os 5 arquitetos em 5 semanas: %s" % (nicho, vistos))
    for a, b in zip(vistos, vistos[1:]):
        checar(a != b, "nicho %r repete %s em semanas seguidas" % (nicho, a))

# 3. A semana 1 de um nicho é o arquétipo que ele já recebia antes.
from vis_leve.pacote import arquetipo_para  # noqa: E402
for nicho in nichos:
    # A época é a semana 0 da rotação; com 5 arquétipos, ela cai no próprio início.
    checar(rotacao.arquetipo_da_semana(nicho, rotacao.EPOCA) == arquetipo_para(nicho),
           "nicho %r nao comeca no arquetipo recomendado" % nicho)

# 4. A semana 2 não é igual à semana 1 (o defeito que o Sistemas apontou).
for nicho in nichos:
    s1 = rotacao.arquetipo_da_semana(nicho, date(2026, 12, 7))
    s2 = rotacao.arquetipo_da_semana(nicho, date(2026, 12, 14))
    checar(s1 != s2, "nicho %r repete o MESMO arquivo na semana 2" % nicho)

# 5. Estabilidade: qualquer dia dentro da mesma semana dá o mesmo arquétipo.
for i in range(7):
    dia = date(2026, 12, 7) + timedelta(days=i)   # segunda a domingo
    checar(rotacao.arquetipo_da_semana("padrao", dia) ==
           rotacao.arquetipo_da_semana("padrao", date(2026, 12, 7)),
           "dia %s saiu da semana de 07/12" % dia)

# 6. Virada de ano não repete nem pula.
for ano in (2024, 2025, 2026, 2027):
    ultimo = date(ano, 12, 31)
    proximo = ultimo + timedelta(days=1)
    a, b = (rotacao.arquetipo_da_semana("padrao", d) for d in (ultimo, proximo))
    if rotacao.segunda_de(ultimo) != rotacao.segunda_de(proximo):
        checar(a != b, "virada %s->%s repetiu %s" % (ano, ano + 1, a))

# 7. Paridade com o JS do navegador.


def esperado_js():
    """O mesmo cálculo, escrito como está em docs/vis-leve.js."""
    achados = []
    for nicho in ("padrao", "fitness", "marketing"):
        for i in range(30):
            d = date(2026, 11, 2) + timedelta(weeks=i)
            achados.append((nicho, d.isoformat(),
                            rotacao.arquetipo_da_semana(nicho, d)))
    return achados


def rodar_js(casos):
    """Pede ao node que calcule pela função do navegador e compara."""
    js = os.path.join(RAIZ, "docs", "vis-leve.js")
    if not os.path.exists(js) or not _tem_node():
        print("(node ausente ou js sem a funcao: paridade nao conferida)")
        return
    entrada = json.dumps([(n, d) for n, d, _ in casos])
    script = """
      const fs = require('fs');
      const src = fs.readFileSync(%r, 'utf8');
      const m = src.match(/var EPOCA_ROTACAO[\\s\\S]*?function arquetipoDaSemana[\\s\\S]*?\\n  }/);
      if (!m) { console.log(JSON.stringify({erro: 'funcao ausente'})); process.exit(0); }
      const NI = %s;
      const MAPA = {padrao:'oferta', fitness:'prova', marketing:'autoridade'};
      eval(m[0]);
      const out = %s.map(([n, d]) =>
        [n, d, arquetipoDaSemana(MAPA[n], NI, new Date(d + 'T12:00:00Z'))]);
      console.log(JSON.stringify(out));
    """ % (js, json.dumps(textos.ARQUETIPOS), entrada)
    saida = subprocess.run(["node", "-e", script], capture_output=True, text=True)
    if saida.returncode != 0:
        FALHAS.append("node falhou: %s" % saida.stderr[:300])
        print("FALHA: node falhou")
        return
    try:
        dados = json.loads(saida.stdout.strip())
    except Exception:
        FALHAS.append("saida do node ilegivel: %r" % saida.stdout[:200])
        return
    if isinstance(dados, dict) and dados.get("erro"):
        FALHAS.append("JS sem arquetipoDaSemana: %s" % dados["erro"])
        print("FALHA: funcao ausente no JS")
        return
    por_chave = {(n, d): a for n, d, a in dados}
    for n, d, a in casos:
        checar(por_chave.get((n, d)) == a,
               "JS diverge do Python em %s/%s: %r x %r"
               % (n, d, por_chave.get((n, d)), a))


def _tem_node():
    try:
        subprocess.run(["node", "--version"], capture_output=True, check=True)
        return True
    except Exception:
        return False


rodar_js(esperado_js())

if FALHAS:
    print("\n%d falha(s)" % len(FALHAS))
    sys.exit(1)
print("rotacao: OK — 5 semanas cobrem os 5 arquitetos, sem repetir em sequencia")
