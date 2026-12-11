# -*- coding: utf-8 -*-
"""Teste do evento de venda e do token semanal.

    python3 testes/teste_evento.py
"""
from __future__ import annotations

import os
import sys
from datetime import date

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ.setdefault("VIS_SEGREDO", "segredo-de-teste-com-32-caracteres!!")

from vis_leve.evento import (Evento, ErroDeEvento, Token, VERSAO_EVENTO,
                             MOEDAS)  # noqa: E402

FALHAS = []


def checar(cond, msg):
    if not cond:
        FALHAS.append(msg)
        print("FALHA:", msg)


def recusa(fn, msg):
    try:
        fn()
    except ErroDeEvento:
        return
    checar(False, "aceitou o que devia recusar: %s" % msg)


t = Token()
# ---------------------------------------------------------------- token
a = t.da_semana("abc123", date(2026, 12, 7))
checar(len(a) == 16, "token deveria ter 16 hex, tem %d" % len(a))
checar(a == t.da_semana("abc123", date(2026, 12, 10)),
       "token mudou dentro da mesma semana")
checar(a != t.da_semana("abc123", date(2026, 12, 14)),
       "token nao rotacionou na semana seguinte")
checar(a != t.da_semana("xyz789", date(2026, 12, 7)),
       "codigos diferentes geraram o mesmo token")
# o código NÃO pode aparecer no token
checar("abc123" not in a, "o token carrega o codigo do aderente")

checar(t.verificar(a, "abc123", date(2026, 12, 7)) is True, "token valido recusado")
checar(t.verificar(a, "abc123", date(2026, 12, 18)) is True,
       "tolerancia de 1 semana nao funcionou")
checar(t.verificar(a, "abc123", date(2026, 12, 25)) is False,
       "token de 2 semanas atras ainda vale")
checar(t.verificar(a, "outro", date(2026, 12, 7)) is False,
       "token vale para outro aderente")
checar(t.verificar("", "abc123", date(2026, 12, 7)) is False, "token vazio aceito")
checar(t.verificar(None, "abc123", date(2026, 12, 7)) is False, "token None aceito")

# segredo fraco tem de recusar, não cair num padrão
recusa(lambda: Token("123456"), "segredo curto")
recusa(lambda: Token(""), "segredo vazio")

# ---------------------------------------------------------------- evento
e = Evento("abc123", "P-1", 497.00, "BRL", "2026-12-11", efetivada=True)
checar(e.valor_centavos == 49700, "valor em centavos errado")
checar(e.devido_centavos() == 497, "1%% de 497,00 deveria ser 4,97")
checar(e.conta is True, "venda efetivada deveria contar")

# data nos dois formatos e data errada recusada — o erro que já custou caro
checar(Evento("a", "P", 1, data="11/12/2026").data == date(2026, 12, 11),
       "DD/MM/AAAA nao foi aceito")
recusa(lambda: Evento("a", "P", 1, data="05081966"), "data sem barra (05081966)")
recusa(lambda: Evento("a", "P", 1, data="2026-13-01"), "mes 13")
recusa(lambda: Evento("a", "P", 1, data=""), "data vazia")

# pedido é obrigatório: sem ele não há estorno (cláusula 4.6)
recusa(lambda: Evento("a", "", 10), "pedido vazio")

# valor
recusa(lambda: Evento("a", "P", "abc"), "valor nao numerico")
recusa(lambda: Evento("a", "P", -5), "valor negativo")
recusa(lambda: Evento("a", "P", True), "valor booleano")
checar(Evento("a", "P", 0).devido_centavos() == 0, "venda zero deveria dar zero")

# moeda
recusa(lambda: Evento("a", "P", 10, moeda="XYZ"), "moeda inventada")
for m in MOEDAS:
    Evento("a", "P", 10, moeda=m)
Evento("a", "P", 10, moeda="brl")

# efetivação e estorno (4.2 / 4.3)
n = Evento("a", "P", 500, efetivada=False)
checar(n.devido_centavos() == 0, "venda nao efetivada gerou divida")
n.efetivada = True
checar(n.devido_centavos() == 500, "venda efetivada deveria dar 5,00")
n.estornada = True
checar(n.devido_centavos() == 0, "venda estornada gerou divida")

# incidência da 4.5
x = Evento("a", "P", 500, efetivada=True, frete=20, imposto=30,
           comissao_terceiro=50, servico_avulso=0)
checar(x.base_centavos == 40000, "base com deducoes errada: %d" % x.base_centavos)
checar(x.devido_centavos() == 400, "1%% da base deveria ser 4,00")
y = Evento("a", "P", 100, efetivada=True, frete=200)
checar(y.base_centavos == 0, "base negativa deveria ser 0, veio %d" % y.base_centavos)

# formato versionado: ida e volta
reg = e.para_registro()
checar(reg["versao"] == VERSAO_EVENTO, "registro sem versao")
checar(reg["semana"].startswith("2026-W"), "semana ausente: %r" % reg["semana"])
checar(Evento.de_registro(reg).para_registro() == reg, "ida e volta mudou o registro")
recusa(lambda: Evento.de_registro({"versao": "9.9"}), "versao desconhecida")
recusa(lambda: Evento.de_registro({}), "registro sem versao")

if FALHAS:
    print("\n%d falha(s)" % len(FALHAS))
    sys.exit(1)
print("evento: OK — token semanal HMAC e formato de evento v%s validados" % VERSAO_EVENTO)
