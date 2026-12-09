# -*- coding: utf-8 -*-
"""VIS leve — a integração, sem as partes pesadas.

O que este pacote É: textos nos 14 idiomas, limites reais de cada canal, o
plano de 30 dias, a projeção de alcance e o registro de rastreio do 1%.
Nada aqui gera imagem.

O que este pacote NÃO é: o desenho do criativo. Esse mora do lado do
navegador (docs/vis-leve.js), que já tem todas as fontes do mundo
instaladas — inclusive japonês, chinês, árabe e hebraico, que custariam
4,7 MB no servidor.

    from vis_leve import pacote, alcance, plano
    p = pacote.montar("Mapa Numerológico", nicho="padroes", lang="ja")

Por que separar: embutir o VIS inteiro custa Pillow + fonte CJK em cada
site, e cada correção vira uma cópia por projeto. Assim a correção é uma
só e vale para todos.
"""
__version__ = "1.0.0"

from . import alcance, pacote, plano, ui, declaracao   # noqa: F401
from .rastreio import Rastreio, PERCENTUAL       # noqa: F401

__all__ = ["pacote", "alcance", "plano", "ui", "declaracao",
           "Rastreio", "PERCENTUAL"]
