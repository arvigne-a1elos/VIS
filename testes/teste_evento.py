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
                             MOEDAS, STATUS)  # noqa: E402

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


HOJE = date(2026, 12, 20)

# ---------------------------------------------------------------- token
t = Token()
a = t.da_semana("abc123", date(2026, 12, 7))
checar(len(a) == 16, "token deveria ter 16 hex, tem %d" % len(a))
checar(a == t.da_semana("abc123", date(2026, 12, 10)),
       "token mudou dentro da mesma semana")
checar(a != t.da_semana("abc123", date(2026, 12, 14)),
       "token nao rotacionou na semana seguinte")
checar(a != t.da_semana("xyz789", date(2026, 12, 7)),
       "codigos diferentes geraram o mesmo token")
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

recusa(lambda: Token("123456"), "segredo curto")
recusa(lambda: Token(""), "segredo vazio")

# ---------------------------------------------------- nomes do consumidor
e = Evento("abc123", "P-1", 497.00, "BRL", "2026-12-01",
           status="pago", data_entrega="2026-12-02")
reg = e.para_registro(HOJE)
for campo in ("codigo_afiliado", "id_pedido", "valor_bruto", "moeda",
              "data_pagamento", "status", "data_entrega"):
    checar(campo in reg, "campo que o consumidor pede esta ausente: %s" % campo)
checar(reg["codigo_afiliado"] == "abc123", "codigo_afiliado errado")
checar(reg["valor_bruto"] == "497.00", "valor_bruto deveria ser texto 497.00")
checar(reg["data_pagamento"] == "2026-12-01", "data de pagamento errada")
checar(reg["status"] == "pago", "status errado")

# ------------------------------------------------- efetivação e prazo
checar(e.efetivada_em(HOJE) is True, "venda paga em 01/12 devia estar efetiva em 20/12")
checar(e.efetivada_em(date(2026, 12, 5)) is False,
       "venda contou antes do prazo de reembolso")
checar(e.fim_do_reembolso == date(2026, 12, 9),
       "fim do reembolso deveria ser entrega + 7 dias, veio %s" % e.fim_do_reembolso)
checar(e.devido_centavos(HOJE) == 497, "1%% de 497,00 deveria ser 4,97")
checar(e.devido_centavos(date(2026, 12, 5)) == 0, "gerou divida antes do prazo")

# sem entrega registrada não há como saber o prazo: não conta
sem_entrega = Evento("a", "P", 500, data_pagamento="2026-12-01", status="pago")
checar(sem_entrega.efetivada_em(HOJE) is False,
       "venda sem data_entrega contou")
checar(sem_entrega.devido_centavos(HOJE) == 0, "venda sem entrega gerou divida")

# status fora de "pago" nunca conta
for st in ("pendente", "estornado", "reembolsado"):
    x = Evento("a", "P", 500, data_pagamento="2026-12-01", status=st,
               data_entrega="2026-12-02")
    checar(x.devido_centavos(HOJE) == 0, "status %s gerou divida" % st)
recusa(lambda: Evento("a", "P", 5, status="cancelado"), "status inventado")

# ---------------------------------------------------------------- entrada
recusa(lambda: Evento("a", "P", 5, status="pago"), "pago sem data_pagamento")
recusa(lambda: Evento("a", "", 10), "id_pedido vazio")
recusa(lambda: Evento("", "P", 10), "codigo vazio")
recusa(lambda: Evento("a", "P", "abc"), "valor nao numerico")
recusa(lambda: Evento("a", "P", -5), "valor negativo")
recusa(lambda: Evento("a", "P", True), "valor booleano")
recusa(lambda: Evento("a", "P", 10, moeda="XYZ"), "moeda inventada")
recusa(lambda: Evento("a", "P", 10, data_pagamento="05081966", status="pago"),
       "data sem barra")
recusa(lambda: Evento("a", "P", 10, data_pagamento="2026-13-01", status="pago"),
       "mes 13")
recusa(lambda: Evento("a", "P", 10, data_pagamento="2026-12-05",
                      data_entrega="2026-12-01", status="pago"),
       "entrega antes do pagamento")

checar(Evento("a", "P", 1, data_pagamento="11/12/2026", status="pago").data_pagamento
       == date(2026, 12, 11), "DD/MM/AAAA nao foi aceito")
checar(Evento("a", "P", 0).devido_centavos() == 0, "venda zero deveria dar zero")
for m in MOEDAS:
    Evento("a", "P", 10, moeda=m)
# estornado e reembolsado só existem sobre um pagamento: exigem data
for st in STATUS:
    Evento("a", "P", 10, status=st, data_pagamento="2026-12-01")
recusa(lambda: Evento("a", "P", 10, status="estornado"),
       "estorno sem data de pagamento (nao ha o que estornar)")

# -------------------------------------------------------- cláusula 4.5
x = Evento("a", "P", 500, "BRL", "2026-12-01", status="pago",
           data_entrega="2026-12-02", frete=20, imposto=30,
           comissao_terceiro=50, servico_avulso=0)
checar(x.base_centavos == 40000, "base com deducoes errada: %d" % x.base_centavos)
checar(x.devido_centavos(HOJE) == 400, "1%% da base deveria ser 4,00")
y = Evento("a", "P", 100, "BRL", "2026-12-01", status="pago",
           data_entrega="2026-12-02", frete=200)
checar(y.base_centavos == 0, "base negativa deveria ser 0, veio %d" % y.base_centavos)

# ---------------------------------------------------------------- formato
checar(reg["versao"] == VERSAO_EVENTO, "registro sem versao")
checar(reg["semana"] == "2026-W49", "semana errada: %r" % reg["semana"])
checar(Evento.de_registro(reg).para_registro(HOJE) == reg,
       "ida e volta mudou o registro")
recusa(lambda: Evento.de_registro({"versao": "9.9"}), "versao desconhecida")
recusa(lambda: Evento.de_registro({}), "registro sem versao")

# o registro tem de ser JSON de verdade (é o que atravessa a fronteira)
import json  # noqa: E402
json.dumps(reg, ensure_ascii=False)

if FALHAS:
    print("\n%d falha(s)" % len(FALHAS))
    sys.exit(1)
print("evento: OK — formato v%s com os nomes do consumidor e token semanal" % VERSAO_EVENTO)
