# -*- coding: utf-8 -*-
"""disco — a base reutilizável da A1ELOS.

O que hoje voa sozinho: fontes (14 idiomas + RTL), códigos de resgate,
paleta tipográfica. O que ainda NÃO está aqui: o kit de PDF (tabelas,
paginação, RTL de tabela) e o i18n do front — os dois seguem dentro do
global-numerology e precisam ser extraídos.

Regra: nada aqui pode conhecer numerologia, produto ou preço.
"""
from . import codigos, fontes, paleta   # noqa: F401

__all__ = ["codigos", "fontes", "paleta"]
__version__ = "0.1.0"
