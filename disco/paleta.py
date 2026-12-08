# -*- coding: utf-8 -*-
"""disco.paleta — cores e estilos de texto para PDF.

Portátil por desenho: só ReportLab. Sem domínio de negócio.
"""
from __future__ import annotations

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
    from reportlab.lib.styles import ParagraphStyle
except ImportError:  # pragma: no cover
    colors = None

# Paleta A1ELOS. Trocar aqui muda todos os projetos que usam o disco.
OURO = "#C9A94E"
ESCURO = "#1A1A1A"
CINZA = "#9E9E9E"
VERDE = "#1F8A4C"
VERMELHO = "#C0392B"
FUNDO_CLARO = "#F7F8FA"

TAM_TITULO = 22
TAM_SUBTITULO = 14
TAM_CORPO = 11


def estilo(nome, size, bold, cor, align, space_before=0, space_after=0,
           fonte=None):
    """ParagraphStyle pronto para o Paragraph.

    ATENÇÃO: passe `bold`/`leading` POR NOME. Uma chamada posicional com
    valor inválido em `alignment` derruba drawPara com
    "UnboundLocalError: dpl" SEM dizer qual parágrafo — sangria de tempo.
    """
    if colors is None:
        raise RuntimeError("reportlab nao instalado")
    if isinstance(cor, str):
        cor = colors.HexColor(cor)
    return ParagraphStyle(
        nome,
        fontName=fonte or ("DejaVu-Bold" if bold else "DejaVu"),
        fontSize=size,
        textColor=cor,
        alignment=align,
        spaceBefore=space_before,
        spaceAfter=space_after,
        leading=size * 1.4,
    )


def cor(nome_hex):
    """Conveniência: '#RRGGBB' -> Color."""
    return colors.HexColor(nome_hex)
