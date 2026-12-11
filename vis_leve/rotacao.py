# -*- coding: utf-8 -*-
"""vis_leve.rotacao — qual dos 5 arquétipos vale nesta semana.

POR QUE ESTE MÓDULO EXISTE
--------------------------
`ARQUETIPO_POR_NICHO` escolhe o gatilho que costuma funcionar primeiro
naquele nicho. Ele é ESTÁTICO: sem rotação, a semana 2 entregava o mesmo
arquivo da semana 1, e o nicho "padrao" entregava "oferta" para sempre.
Cobrar por semana um material que não muda é vender o mesmo produto duas
vezes.

O QUE ELE GARANTE
-----------------
1. Duas semanas seguidas NUNCA dão o mesmo arquétipo.
2. A semana de quem já usa não é arbitrária: começa no arquétipo
   recomendado para o nicho (o mesmo de antes), então não se perde o
   material que funcionava.
3. É determinístico e verificável: mesma data, mesmo resultado, em
   Python e no navegador. O JS tem a MESMA regra em docs/vis-leve.js
   (função `arquetipoDaSemana`) e `testes/teste_rotacao.py` compara os
   dois numa bateria de datas.

A REGRA
-------
- A semana começa na SEGUNDA (ISO 8601), como o prazo de declaração do
  contrato (cláusula 5.4).
- Conta-se a semana a partir de uma segunda-feira fixa (2024-01-01) —
  não do número da semana ISO. O número ISO volta a 1 em janeiro, e com
  ele a rotação repetiria ou pularia um arquétipo na virada do ano.
- O deslocamento é `semanas % 5`, somado à posição do arquétipo do nicho
  na lista dos cinco.

    from vis_leve.rotacao import arquetipo_da_semana, chave_semana
    arquetipo_da_semana("fitness")
    arquetipo_da_semana("padrao", date(2026, 12, 7))
"""
from __future__ import annotations

from datetime import date, timedelta

from . import textos
from .pacote import arquetipo_para

# Segunda-feira. 2024-01-01 é segunda — conferido em teste.
EPOCA = date(2024, 1, 1)


def segunda_de(d=None):
    """A segunda-feira da semana de `d` (hoje, se omitido)."""
    d = d or date.today()
    return d - timedelta(days=d.weekday())


def semanas_desde_epoca(d=None):
    """Quantas semanas (segundas-feiras) desde a época. Pode ser negativo."""
    return (segunda_de(d) - EPOCA).days // 7


def posicao_na_semana(d=None):
    """0..4 — o degrau da rotação nesta semana."""
    return semanas_desde_epoca(d) % len(textos.ARQUETIPOS)


def ordem_do_nicho(nicho):
    """Os cinco arquétipos na ordem em que ESTE nicho os recebe.

    Começa no recomendado do nicho e segue o ciclo global. Assim as
    primeiras cinco semanas cobrem os cinco, sem repetir nenhum.
    """
    lista = list(textos.ARQUETIPOS)
    inicio = lista.index(arquetipo_para(nicho))
    return lista[inicio:] + lista[:inicio]


def arquetipo_da_semana(nicho, d=None):
    """O arquétipo que o aderente deste nicho recebe na semana de `d`."""
    return ordem_do_nicho(nicho)[posicao_na_semana(d)]


def chave_semana(d=None):
    """Chave estável da semana, a mesma do contrato e do painel: 2026-W50."""
    ano, semana, _ = (d or date.today()).isocalendar()
    return "%d-W%02d" % (ano, semana)


def plano_de_cinco_semanas(nicho, d=None):
    """Conferência: as cinco semanas seguintes, com o arquétipo de cada uma.

    Serve para o painel mostrar ao aderente que o material muda de
    verdade — e para o teste provar que não há repetição em sequência.
    """
    hoje = segunda_de(d)
    saida = []
    for i in range(len(textos.ARQUETIPOS)):
        dia = hoje + timedelta(weeks=i)
        saida.append({
            "semana": chave_semana(dia),
            "inicio": dia.isoformat(),
            "arquetipo": arquetipo_da_semana(nicho, dia),
        })
    return saida
