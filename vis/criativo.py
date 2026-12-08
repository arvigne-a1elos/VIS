# -*- coding: utf-8 -*-
"""vis.criativo — gera o criativo visual (pin/banner) com Pillow.

Zero rede, zero API paga. Composição determinística a partir de:
arquétipo (oferta, prova, urgência, benefício, autoridade) + paleta +
tipografia grande.

    from vis.criativo import gerar
    caminho = gerar({"titulo": "Desconto hoje", "subtitulo": "…",
                     "cta": "Ver oferta", "arquetipo": "oferta"},
                    formato="pin", saida="pin.png")

FORMATOS
    pin     1000x1500  (Pinterest, proporção 2:3)
    quadrado 1080x1080 (Instagram)
    banner  1200x628   (display/social horizontal)

POR QUE PILLOW E NÃO IA DE IMAGEM
    IA de imagem custa por uso. O objetivo do VIS é ser propulsor
    gratuito. Composição determinística também resolve o problema real
    do criativo de oferta: contraste, tipografia legível e um CTA.
"""
from __future__ import annotations

import os

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError as erro:  # pragma: no cover
    raise ImportError("Pillow nao instalado: pip install pillow") from erro

AQUI = os.path.dirname(os.path.abspath(__file__))

FORMATOS = {
    "pin": (1000, 1500),
    "quadrado": (1080, 1080),
    "banner": (1200, 628),
}

# Paleta por arquétipo: a cor carrega o gatilho.
# Urgência usa quente; autoridade usa escuro; prova usa verde.
PALETAS = {
    "oferta":     {"fundo": "#0E1B2C", "destaque": "#C9A94E", "texto": "#FFFFFF"},
    "prova":      {"fundo": "#10321F", "destaque": "#3FBF77", "texto": "#FFFFFF"},
    "urgencia":   {"fundo": "#3A0E0E", "destaque": "#E8543F", "texto": "#FFFFFF"},
    "beneficio":  {"fundo": "#131A33", "destaque": "#5B8DEF", "texto": "#FFFFFF"},
    "autoridade": {"fundo": "#1A1A1A", "destaque": "#C9A94E", "texto": "#FFFFFF"},
    "padrao":     {"fundo": "#0E1B2C", "destaque": "#C9A94E", "texto": "#FFFFFF"},
}

_CANDIDATOS_FONTE = (
    os.path.join(AQUI, "..", "disco", "fonts"),
    "disco/fonts", "static/fonts", "fonts",
    "/usr/share/fonts/truetype/dejavu",
)


def _fonte(tamanho, negrito=True):
    """TTF de verdade. Sem ele o texto sai pequeno e ilegível."""
    arquivo = "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"
    for base in _CANDIDATOS_FONTE:
        caminho = os.path.join(base, arquivo)
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def _quebrar(texto, fonte, largura_max):
    """Quebra em linhas que caibam na largura, sem cortar palavra."""
    palavras = str(texto or "").split()
    linhas, atual = [], ""
    for palavra in palavras:
        teste = (atual + " " + palavra).strip()
        if fonte.getlength(teste) <= largura_max:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas or [""]


def _ajustar(texto, largura_max, altura_max, tam_inicial, tam_minimo=18):
    """Maior tamanho de fonte que cabe na caixa."""
    tam = tam_inicial
    while tam > tam_minimo:
        f = _fonte(tam)
        linhas = _quebrar(texto, f, largura_max)
        altura = len(linhas) * (tam * 1.25)
        if altura <= altura_max:
            return f, linhas, tam
        tam -= 4
    f = _fonte(tam_minimo)
    return f, _quebrar(texto, f, largura_max), tam_minimo


def gerar(dados, formato="pin", saida="criativo.png"):
    """Desenha o criativo e devolve o caminho.

    dados: {"titulo", "subtitulo", "cta", "arquetipo", "selo" (opcional)}
    """
    largura, altura = FORMATOS.get(formato, FORMATOS["pin"])
    arquetipo = (dados.get("arquetipo") or "padrao").lower()
    p = PALETAS.get(arquetipo, PALETAS["padrao"])

    img = Image.new("RGB", (largura, altura), p["fundo"])
    d = ImageDraw.Draw(img)

    margem = int(largura * 0.08)
    util = largura - margem * 2

    # faixa de destaque no topo
    d.rectangle([0, 0, largura, int(altura * 0.012)], fill=p["destaque"])

    y = int(altura * 0.10)

    # selo opcional (ex.: "OFERTA", "-30% HOJE")
    selo = (dados.get("selo") or "").strip()
    if selo:
        f_selo = _fonte(int(altura * 0.032))
        tw = f_selo.getlength(selo)
        ph = int(altura * 0.055)
        d.rounded_rectangle([margem, y, margem + tw + 40, y + ph], radius=8,
                            fill=p["destaque"])
        d.text((margem + 20, y + ph / 2), selo, font=f_selo,
               fill=p["fundo"], anchor="lm")
        y += ph + int(altura * 0.05)

    # título: ocupa o miolo
    f_tit, linhas_tit, tam_tit = _ajustar(
        dados.get("titulo", ""), util, int(altura * 0.34),
        tam_inicial=int(altura * 0.085))
    for linha in linhas_tit:
        d.text((largura // 2, y), linha, font=f_tit, fill=p["texto"],
               anchor="ma")
        y += int(tam_tit * 1.25)

    # subtítulo
    sub = (dados.get("subtitulo") or "").strip()
    if sub:
        y += int(altura * 0.03)
        f_sub = _fonte(int(altura * 0.028), negrito=False)
        for linha in _quebrar(sub, f_sub, util):
            d.text((largura // 2, y), linha, font=f_sub,
                   fill="#D8DDE3", anchor="ma")
            y += int(altura * 0.028) + 6

    # CTA: botão sólido, sempre no terço inferior
    cta = (dados.get("cta") or "").strip()
    if cta:
        f_cta = _fonte(int(altura * 0.034))
        tw = f_cta.getlength(cta)
        bw, bh = tw + int(largura * 0.16), int(altura * 0.075)
        bx = (largura - bw) // 2
        by = int(altura * 0.80)
        d.rounded_rectangle([bx, by, bx + bw, by + bh],
                            radius=int(bh / 2), fill=p["destaque"])
        d.text((largura // 2, by + bh / 2), cta, font=f_cta,
               fill=p["fundo"], anchor="mm")

    # rodapé discreto
    f_pe = _fonte(int(altura * 0.018), negrito=False)
    d.text((largura // 2, altura - int(altura * 0.035)),
           dados.get("rodape", ""), font=f_pe, fill="#8A94A0", anchor="mm")

    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    img.save(saida, "PNG", optimize=True)
    return saida
