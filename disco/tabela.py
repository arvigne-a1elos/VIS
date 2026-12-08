# -*- coding: utf-8 -*-
"""disco.tabela — tabela de PDF que respeita o idioma.

Portátil por desenho: só ReportLab + disco.paleta.

    from disco.tabela import tabela
    t = tabela([["الاسم", "الطاقة"], ["أنطونيو", "7"]], lang="ar")

A ARMADILHA QUE ESTE MÓDULO EXISTE PARA EVITAR
---------------------------------------------
`Table` do ReportLab usa Helvetica por padrão e IGNORA a fonte que você
definiu no estilo dos Paragraphs. Resultado: um PDF em árabe com o texto
dos parágrafos certo e a TABELA saindo "nnnnnnn". Medido, e a causa não
é óbvia: a fonte é herdada de place, não do conteúdo.

Por isso toda tabela aqui sai com FONTNAME explícito por idioma, e o
alinhamento vira à direita em RTL.
"""
from __future__ import annotations

from . import fontes, paleta

try:
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle
except ImportError:  # pragma: no cover
    Table = None


def tabela(dados, lang="pt", larguras=None, cabecalho=True,
           tamanho=10, alinhamento=None, grade="horizontal",
           cor_cabecalho=None, zebra=True):
    """Table pronta: fonte do idioma, RTL quando precisa, cabeçalho em negrito.

    dados       lista de listas (str). A primeira linha é o cabeçalho.
    larguras    lista de larguras em pontos; None deixa o ReportLab calcular.
    grade       "horizontal" (padrão, menos poluído), "completa" ou None.
    """
    if Table is None:
        raise RuntimeError("reportlab nao instalado")

    reg, negrito = fontes.fonte_para(lang)
    rtl = lang in fontes.IDIOMAS_RTL
    if alinhamento is None:
        alinhamento = "RIGHT" if rtl else "LEFT"

    linhas = [[fontes.preparar_texto(str(c or ""), lang) for c in linha]
              for linha in dados]

    t = Table(linhas, colWidths=larguras, repeatRows=1 if cabecalho else 0)

    comandos = [
        ("FONTNAME", (0, 0), (-1, -1), reg),      # <- a linha que salva o PDF
        ("FONTSIZE", (0, 0), (-1, -1), tamanho),
        ("ALIGN", (0, 0), (-1, -1), alinhamento),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    if cabecalho:
        comandos += [
            ("FONTNAME", (0, 0), (-1, 0), negrito),
            ("BACKGROUND", (0, 0), (-1, 0),
             paleta.cor(cor_cabecalho or paleta.OURO)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ]
    if zebra:
        for i in range(1 if cabecalho else 0, len(linhas)):
            if i % 2 == 0:
                comandos.append(("BACKGROUND", (0, i), (-1, i),
                                 paleta.cor(paleta.FUNDO_CLARO)))
    if grade == "horizontal":
        comandos += [("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8DDE3"))]
    elif grade == "completa":
        comandos += [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8DDE3"))]

    t.setStyle(TableStyle(comandos))
    return t


def paragrafo_celula(texto, lang="pt", tamanho=10, negrito=False):
    """Paragraph para célula (quebra de linha automática), já na fonte certa.

    Célula com LISTA de flowables + ALIGN quebra no ReportLab: use isto,
    que devolve um Paragraph único.
    """
    from reportlab.platypus import Paragraph
    reg, bld = fontes.fonte_para(lang)
    from reportlab.lib.enums import TA_LEFT, TA_RIGHT
    al = TA_RIGHT if lang in fontes.IDIOMAS_RTL else TA_LEFT
    st = paleta.estilo("cel", tamanho, negrito, paleta.ESCURO, al,
                       fonte=(bld if negrito else reg))
    return Paragraph(fontes.preparar_texto(str(texto or ""), lang), st)
