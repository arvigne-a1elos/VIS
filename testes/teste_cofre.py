# -*- coding: utf-8 -*-
"""Teste das travas de acesso e de armazenamento.

    python3 testes/teste_cofre.py
"""
from __future__ import annotations

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from vis_leve.cofre import (AcessoNegado, ConfiguracaoInvalida,  # noqa: E402
                            exigir_armazenamento, exigir_chave)

FALHAS = []


def checar(cond, msg):
    if not cond:
        FALHAS.append(msg)
        print("FALHA:", msg)


def recusa(fn, exc, msg):
    try:
        fn()
    except exc:
        return
    except Exception as e:
        checar(False, "%s (levantou %r)" % (msg, e))
        return
    checar(False, "aceitou o que devia recusar: %s" % msg)


limpar = ("VIS_CHAVE", "VIS_ADMIN", "AMBIENTE", "RENDER", "VIS_DB")
guardado = {k: os.environ.get(k) for k in limpar}


def repor(**env):
    for k in limpar:
        os.environ.pop(k, None)
    for k, v in env.items():
        os.environ[k] = v


# ------------------------------------------------------- chave de acesso
# O DEFEITO MEDIDO: sem VIS_ADMIN configurada a rota ficava ABERTA.
repor()                                            # nada configurado
recusa(lambda: exigir_chave(""), AcessoNegado,
       "declaracao passou sem nenhuma chave configurada (a falha de producao)")
recusa(lambda: exigir_chave("qualquer"), AcessoNegado,
       "aceitou chave com o servidor sem segredo")

repor(VIS_CHAVE="chave-certa-do-aderente")
recusa(lambda: exigir_chave(""), AcessoNegado, "aceitou chave vazia")
recusa(lambda: exigir_chave(None), AcessoNegado, "aceitou chave None")
recusa(lambda: exigir_chave("errada"), AcessoNegado, "aceitou chave errada")
recusa(lambda: exigir_chave("chave-certa"), AcessoNegado, "aceitou chave parcial")
exigir_chave("chave-certa-do-aderente")            # não deve levantar

# o nome antigo continua valendo: não quebrar quem já configurou
repor(VIS_ADMIN="legado")
exigir_chave("legado")
repor(VIS_CHAVE="nova", VIS_ADMIN="legado")
exigir_chave("nova")                                # o novo tem precedência
recusa(lambda: exigir_chave("legado"), AcessoNegado,
       "aceitou o segredo antigo quando o novo esta definido")

# -------------------------------------------------- armazenamento
repor()                                            # local, sem ambiente
checar(exigir_armazenamento() == "vis_aderentes.db",
       "fora de producao o SQLite local e legitimo")

repor(AMBIENTE="producao")
recusa(lambda: exigir_armazenamento("vis_aderentes.db"), ConfiguracaoInvalida,
       "aceitou SQLite local em producao (perde a declaracao a cada reinicio)")

repor(RENDER="true")                               # o Render define sozinho
recusa(lambda: exigir_armazenamento("vis_aderentes.db"), ConfiguracaoInvalida,
       "nao reconheceu RENDER=true como producao")

repor(AMBIENTE="producao", VIS_DB="postgres://u:p@host/db")
checar(exigir_armazenamento().startswith("postgres"),
       "recusou um endereco de Postgres valido")
checar(exigir_armazenamento("sqlite:///tmp/x.db") == "sqlite:///tmp/x.db",
       "recusou sqlite:/// explicito, que e escolha consciente")

# ------------------------------------------------------------- repor
for k, v in guardado.items():
    if v is None:
        os.environ.pop(k, None)
    else:
        os.environ[k] = v

if FALHAS:
    print("\n%d falha(s)" % len(FALHAS))
    sys.exit(1)
print("cofre: OK — declaracao fecha sem segredo e SQLite volatil e recusado")
