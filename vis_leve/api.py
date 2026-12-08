# -*- coding: utf-8 -*-
"""vis_leve.api — o VIS leve como rota de servidor.

Duas rotas, ambas de leitura e ambas sem segredo:

    GET /api/vis               o pacote do site, no idioma pedido
    GET /api/vis/criativo.png  o criativo desenhado sob demanda (opcional)

A segunda é OPCIONAL e por isso o Pillow é importado dentro da função:
num servidor sem Pillow o módulo inteiro continua importando e a rota
avisa que está indisponível, em vez de derrubar o processo no import.

Por que a rota existe, se o navegador já desenha: o criativo do navegador
serve para a pessoa VER e BAIXAR. O PNG do servidor serve para quem quer
o arquivo pronto numa automação (um POST de rede social, por exemplo).
"""
from __future__ import annotations

from fastapi import HTTPException, Query, Response

from . import pacote as _pacote

IDIOMAS = tuple(_pacote.textos.TEXTOS.keys())


def registrar(app, prefixo="/api/vis", produto_padrao=""):
    """Liga as rotas do VIS leve a um app FastAPI.

        from vis_leve.api import registrar
        registrar(app, produto_padrao="Mapa Numerológico")
    """

    @app.get(prefixo)
    def vis_pacote(produto: str = Query(default="", max_length=80),
                   nicho: str = Query(default="padrao", max_length=40),
                   lang: str = Query(default="pt", max_length=8),
                   link: str = Query(default="", max_length=500),
                   aderente: str = Query(default="", max_length=40),
                   arquetipo: str = Query(default="", max_length=20)):
        idioma = (lang or "pt").lower()[:2]
        if idioma not in IDIOMAS:
            idioma = "pt"
        nome = (produto or produto_padrao or "o produto").strip()[:80]
        p = _pacote.montar(nome, nicho=nicho, lang=idioma,
                           arquetipo=(arquetipo or None),
                           link=link, marca="")
        p["idioma"] = idioma
        from .ui import ui as _ui
        p["ui"] = _ui(idioma)
        p["rastreio"] = {"parametro": "vis", "aderente": aderente}
        return p

    @app.get(prefixo + "/criativo.png")
    def vis_criativo(produto: str = Query(default="", max_length=80),
                     nicho: str = Query(default="padrao", max_length=40),
                     lang: str = Query(default="pt", max_length=8),
                     formato: str = Query(default="quadrado", max_length=10),
                     arquetipo: str = Query(default="", max_length=20)):
        try:
            from . import png            # importa Pillow só aqui
        except ImportError:
            raise HTTPException(
                status_code=503,
                detail=("Geracao de PNG indisponivel neste servidor "
                        "(Pillow ausente). Use o criativo do navegador."))
        idioma = (lang or "pt").lower()[:2]
        nome = (produto or produto_padrao or "o produto").strip()[:80]
        dados = png.preparar(nome, nicho=nicho, lang=idioma,
                             arquetipo=(arquetipo or None))
        try:
            conteudo = png.bytes_png(dados, formato=formato, lang=idioma)
        except Exception as erro:
            raise HTTPException(status_code=500,
                                detail="falha ao desenhar: %s" % erro)
        return Response(content=conteudo, media_type="image/png",
                        headers={"Cache-Control": "public, max-age=86400"})

    return app
