# -*- coding: utf-8 -*-
"""vis_leve.png — o criativo em PNG, só no servidor que já tem Pillow.

Este módulo é a ÚNICA parte do VIS leve que precisa de Pillow, e é por
isso que ele é separado: quem não quer desenhar no servidor nunca o
importa, e o pacote inteiro instala sem dependência nenhuma.

    from vis_leve import png
    dados = png.preparar("Mapa Numerológico", lang="ja")
    png.bytes_png(dados, formato="quadrado")

O desenho é o mesmo de vis/criativo.py, sem reescrever: aqui só entram as
fontes por idioma e o preparo do texto. Assim o PNG do servidor e o
criativo do navegador não divergem na cor nem na disposição.
"""
from __future__ import annotations

import io
import os

from . import pacote as _pacote

FORMATOS = {
    "pin": (1000, 1500),
    "quadrado": (1080, 1080),
    "banner": (1200, 628),
}

PALETAS = {
    "oferta":     {"fundo": "#0E1B2C", "destaque": "#C9A94E"},
    "prova":      {"fundo": "#10321F", "destaque": "#3FBF77"},
    "urgencia":   {"fundo": "#3A0E0E", "destaque": "#E8543F"},
    "beneficio":  {"fundo": "#131A33", "destaque": "#5B8DEF"},
    "autoridade": {"fundo": "#1A1A1A", "destaque": "#C9A94E"},
    "padrao":     {"fundo": "#0E1B2C", "destaque": "#C9A94E"},
}

_CJK = {"ja": "NotoSansJP-Bold.ttf", "zh": "NotoSansSC-Bold.ttf"}

_AQUI = os.path.dirname(os.path.abspath(__file__))
_CANDIDATOS = (
    os.path.join(_AQUI, "fonts"),                         # se você copiar
    os.path.join(_AQUI, "..", "disco", "fonts"),
    "disco/fonts", "static/fonts", "fonts",
    "/usr/share/fonts/truetype/dejavu",
)


def preparar(produto, nicho="padrao", lang="pt", arquetipo=None, marca=""):
    """Os mesmos campos que o navegador desenha."""
    p = _pacote.montar(produto, nicho=nicho, lang=lang,
                       arquetipo=arquetipo, marca=marca)
    c = p["criativo"]
    return {
        "titulo": c["titulo"],
        "subtitulo": c["subtitulo"],
        "cta": c["cta"],
        "selo": c["selo"],
        "arquetipo": c["arquetipo"],
        "rodape": marca,
        "lang": lang,
    }


def _fonte(tamanho, negrito=True, lang="pt"):
    from PIL import ImageFont
    arquivo = _CJK.get(lang) or ("DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf")
    for base in _CANDIDATOS:
        caminho = os.path.join(base, arquivo)
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def _quebrar(texto, fonte, largura_max):
    palavras = str(texto or "").split()
    linhas, atual = [], ""
    for palavra in palavras:
        teste = (atual + " " + palavra).strip()
        if not atual or fonte.getlength(teste) <= largura_max:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas or [""]


def _ajustar(texto, largura_max, altura_max, tam_inicial, lang, tam_minimo=18):
    tam = tam_inicial
    while tam > tam_minimo:
        f = _fonte(tam, lang=lang)
        linhas = _quebrar(texto, f, largura_max)
        if len(linhas) * tam * 1.28 <= altura_max:
            return f, linhas, tam
        tam -= 4
    f = _fonte(tam_minimo, lang=lang)
    return f, _quebrar(texto, f, largura_max), tam_minimo


def desenhar(dados, formato="quadrado"):
    """Devolve o objeto Image do Pillow."""
    from PIL import Image, ImageDraw

    lang = (dados.get("lang") or "pt").lower()[:2]
    W, H = FORMATOS.get(formato, FORMATOS["quadrado"])
    p = PALETAS.get((dados.get("arquetipo") or "padrao").lower(), PALETAS["padrao"])

    img = Image.new("RGB", (W, H), p["fundo"])
    d = ImageDraw.Draw(img)
    margem = int(W * 0.08)
    util = W - margem * 2

    d.rectangle([0, 0, W, max(6, int(H * 0.012))], fill=p["destaque"])
    y = int(H * 0.10)

    selo = (dados.get("selo") or "").strip()
    if selo:
        f_selo = _fonte(int(H * 0.032), lang=lang)
        tw = f_selo.getlength(selo)
        ph = int(H * 0.055)
        d.rounded_rectangle([margem, y, margem + tw + 40, y + ph],
                            radius=8, fill=p["destaque"])
        d.text((margem + 20, y + ph / 2), selo, font=f_selo,
               fill=p["fundo"], anchor="lm")
        y += ph + int(H * 0.05)

    f_tit, linhas, tam = _ajustar(dados.get("titulo", ""), util, int(H * 0.34),
                                  int(H * 0.085), lang)
    for linha in linhas:
        d.text((W // 2, y), linha, font=f_tit, fill="#FFFFFF", anchor="ma")
        y += int(tam * 1.28)

    sub = (dados.get("subtitulo") or "").strip()
    if sub:
        y += int(H * 0.03)
        tam_sub = int(H * 0.028)
        f_sub = _fonte(tam_sub, negrito=False, lang=lang)
        for linha in _quebrar(sub, f_sub, util):
            if y > H * 0.75:
                break
            d.text((W // 2, y), linha, font=f_sub, fill="#D8DDE3", anchor="ma")
            y += tam_sub + 8

    cta = (dados.get("cta") or "").strip()
    if cta:
        f_cta = _fonte(int(H * 0.034), lang=lang)
        tw = f_cta.getlength(cta)
        bw, bh = tw + int(W * 0.16), int(H * 0.075)
        bx, by = (W - bw) // 2, int(H * 0.80)
        d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=int(bh / 2),
                            fill=p["destaque"])
        d.text((W // 2, by + bh / 2), cta, font=f_cta, fill=p["fundo"], anchor="mm")

    if dados.get("rodape"):
        f_pe = _fonte(int(H * 0.018), negrito=False, lang=lang)
        d.text((W // 2, H - int(H * 0.035)), dados["rodape"], font=f_pe,
               fill="#8A94A0", anchor="mm")

    return img


def bytes_png(dados, formato="quadrado"):
    """Os bytes do PNG, para responder direto de uma rota."""
    buf = io.BytesIO()
    desenhar(dados, formato=formato).save(buf, "PNG", optimize=True)
    return buf.getvalue()
