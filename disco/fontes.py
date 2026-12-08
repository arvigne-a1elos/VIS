# -*- coding: utf-8 -*-
"""disco.fontes — fontes, direção de escrita e normalização, para 14 idiomas.

Portátil por desenho: só a biblioteca padrão + ReportLab. Não conhece
nenhum domínio de negócio (numerologia, produto, preço). Pode ser copiado
para qualquer projeto que gere PDF em vários idiomas.

    from disco.fontes import fonte_para, registrar_tudo, preparar_texto
    registrar_tudo()
    regular, negrito = fonte_para("ar")

CONTRATO
--------
fonte_para(lang) -> (nome_regular, nome_negrito)
    Sempre devolve dois nomes REGISTRADOS no ReportLab. Se o idioma não
    existir, cai em "en". Nunca lança.

registrar_tudo() -> dict
    Registra todas as fontes de todos os idiomas e devolve
    {lang: (regular, negrito)}. Chamar uma vez, no início do processo.

preparar_texto(texto, lang) -> str
    Deixa o texto seguro para o ReportLab. Hoje é IDENTIDADE: o ReportLab
    já aplica bidi e shaping sozinho. Aplicar reshaper/bidi por fora
    INVERTE o que ele faz certo (medido: "توافق الفريق" saía espelhado).
    Mantida na API para que quem chama não precise saber disso.

DÍVIDA CONHECIDA
----------------
As fontes CJK (japonês, chinês) vêm das fontes embutidas do ReportLab
(HeiseiKakuGo, STSong-Light), que NÃO precisam de arquivo. Árabe e
hebraico usam DejaVu, que precisa dos .ttf em static/fonts/ ou no sistema.
Se o DejaVu não for encontrado, cai em Helvetica — e o árabe sai em branco.
Verificar em produção sempre.
"""
from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)

try:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.pdfbase.ttfonts import TTFont
except ImportError:  # pragma: no cover
    pdfmetrics = None
    UnicodeCIDFont = None
    TTFont = None

# idiomas que se escrevem da direita para a esquerda
IDIOMAS_RTL = {"he", "ar"}

IDIOMAS = ["pt", "en", "es", "it", "fr", "de", "ja", "zh", "ru", "he", "ar",
           "id", "tr", "vi"]

# CJK: fontes CID embutidas no ReportLab, sem arquivo externo
_CJK = {"ja": "HeiseiKakuGo-W5", "zh": "STSong-Light"}

# caminhos onde procurar o TTF, em ordem de preferência
# o proprio pacote vem primeiro: assim o disco nao depende de o sistema
# ter DejaVu instalado (o Render nao tem, e o arabe sairia em branco).
_AQUI = os.path.dirname(os.path.abspath(__file__))
_CAMINHOS = (
    os.path.join(_AQUI, "fonts"),      # vem junto no pacote
    "static/fonts/", "fonts/", "assets/fonts/",
    "/usr/share/fonts/truetype/dejavu/",
    "/usr/share/fonts/TTF/",
)


def _achar(nome_arquivo):
    """Primeiro caminho existente para o arquivo, ou None."""
    for base in _CAMINHOS:
        caminho = os.path.join(base, nome_arquivo)
        if os.path.exists(caminho):
            return caminho
    return None


def _registrar_ttf(registro, arquivo):
    """Registra um TTF. Devolve True se conseguiu."""
    if pdfmetrics is None:
        return False
    if registro in pdfmetrics.getRegisteredFontNames():
        return True
    caminho = _achar(arquivo)
    if not caminho:
        logger.warning("disco.fontes: %s nao encontrado em %s",
                       arquivo, list(_CAMINHOS))
        return False
    try:
        pdfmetrics.registerFont(TTFont(registro, caminho))
        return True
    except Exception as erro:  # noqa: BLE001
        logger.warning("disco.fontes: falha ao registrar %s: %s", registro, erro)
        return False


def registrar_tudo():
    """Registra todas as fontes. Devolve {lang: (regular, negrito)}."""
    if pdfmetrics is None:
        return {}
    # DejaVu cobre latim + cirílico + grego + hebraico + árabe.
    # É a única que serve para he/ar: NotoNaskhArabic e NotoSansHebrew
    # não têm glifo latino e o nome do cliente sai em BRANCO.
    _registrar_ttf("DejaVu", "DejaVuSans.ttf")
    _registrar_ttf("DejaVu-Bold", "DejaVuSans-Bold.ttf")

    # CJK: registrar as CID uma vez cada
    for fonte in _CJK.values():
        if fonte not in pdfmetrics.getRegisteredFontNames():
            try:
                pdfmetrics.registerFont(UnicodeCIDFont(fonte))
            except Exception as erro:  # noqa: BLE001
                logger.warning("disco.fontes: falha em %s: %s", fonte, erro)

    # registerFontFamily é OBRIGATÓRIO além de registerFont: sem ele,
    # Paragraph estoura com "ps2tt" ao pedir negrito.
    try:
        from reportlab.pdfbase.pdfmetrics import registerFontFamily
        registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold",
                           italic="DejaVu", boldItalic="DejaVu-Bold")
    except Exception as erro:  # noqa: BLE001
        logger.warning("disco.fontes: registerFontFamily: %s", erro)

    return {idioma: fonte_para(idioma) for idioma in IDIOMAS}


def fonte_para(lang):
    """(regular, negrito) registrados para o idioma. Nunca lança."""
    idioma = (lang or "pt").split("-")[0].split("_")[0].lower()
    if idioma in _CJK:
        fonte = _CJK[idioma]
        return (fonte, fonte)
    return ("DejaVu", "DejaVu-Bold")


def preparar_texto(texto, lang):
    """Identidade por decisão, ver DÍVIDA CONHECIDA no topo do módulo."""
    return texto


def latinizar_para_rtl(texto, lang):
    """Compatibilidade: hoje não transforma nada, pelo mesmo motivo."""
    return texto
