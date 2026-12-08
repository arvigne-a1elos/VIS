# -*- coding: utf-8 -*-
"""vis.ponte — gera a página ponte como HTML autossuficiente.

Uma ponte é: imagem + promessa + botão para a oferta oficial.
O arquivo sai autossuficiente (CSS embutido, imagem em base64 se pequena)
para funcionar em qualquer hospedagem gratuita ou aberto do próprio disco.

POR QUE HTML E NÃO NOTION/CARRD
    Notion e Carrd exigem conta e login em cada cliente. GitHub Pages é
    gratuito, permanente e não pede cartão. O HTML também não depende de
    nenhum serviço sobreviver.

    from vis.ponte import gerar
    gerar({"titulo": "...", "promessa": "...", "cta": "...",
           "link": "https://...", "imagem": "pin.png"}, "ponte.html")
"""
from __future__ import annotations

import base64
import html
import os

MODELO = """<!DOCTYPE html>
<html lang="{lang}" dir="{dir}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="{promessa}">
<meta property="og:title" content="{titulo}">
<meta property="og:description" content="{promessa}">
<meta property="og:image" content="{og_imagem}">
<style>
  :root {{ --fundo:{fundo}; --destaque:{destaque}; --texto:{texto}; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ background:var(--fundo); color:var(--texto);
         font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,
                     "Helvetica Neue",Arial,sans-serif;
         min-height:100vh; display:flex; align-items:center;
         justify-content:center; padding:24px; }}
  .caixa {{ max-width:560px; width:100%; text-align:center; }}
  .selo {{ display:inline-block; background:var(--destaque); color:var(--fundo);
          font-weight:800; font-size:.72rem; letter-spacing:.12em;
          padding:5px 14px; border-radius:4px; margin-bottom:20px;
          text-transform:uppercase; }}
  h1 {{ font-size:clamp(1.7rem,6vw,2.6rem); line-height:1.15;
        font-weight:800; margin-bottom:16px; }}
  .promessa {{ font-size:clamp(.95rem,3.2vw,1.1rem); color:#D8DDE3;
              line-height:1.55; margin-bottom:26px; }}
  .imagem {{ width:100%; border-radius:12px; margin-bottom:26px;
            display:block; }}
  .botao {{ display:block; background:var(--destaque); color:var(--fundo);
           text-decoration:none; font-weight:800;
           font-size:clamp(1rem,3.6vw,1.15rem);
           padding:18px 28px; border-radius:999px; margin-bottom:18px;
           transition:transform .12s ease; }}
  .botao:hover {{ transform:translateY(-2px); }}
  .aviso {{ font-size:.78rem; color:#8A94A0; line-height:1.5; }}
  .aviso a {{ color:#8A94A0; }}
</style>
</head>
<body>
<main class="caixa">
  {selo_html}
  <h1>{titulo}</h1>
  <p class="promessa">{promessa}</p>
  {imagem_html}
  <a class="botao" href="{link}" target="_blank" rel="noopener nofollow">{cta}</a>
  <p class="aviso">{aviso}</p>
</main>
</body>
</html>
"""

AVISO = {
    "pt": "Esta página contém link de afiliado. Você é direcionado à página "
          "oficial do produto, onde a compra acontece com segurança.",
    "en": "This page contains an affiliate link. You are sent to the official "
          "product page, where the purchase happens securely.",
    "es": "Esta página contiene un enlace de afiliado. Serás dirigido a la "
          "página oficial del producto, donde la compra se realiza con seguridad.",
}
RTL = {"ar", "he"}


def _embutir_imagem(caminho, limite=180_000):
    """Devolve (tag img ou "", data-uri ou "").

    Acima do limite não embute: o HTML ficaria pesado e lento no celular.
    Nesse caso devolve só o nome do arquivo, para a pessoa subir junto.
    """
    if not caminho or not os.path.exists(caminho):
        return "", ""
    dados = open(caminho, "rb").read()
    nome = os.path.basename(caminho)
    if len(dados) > limite:
        return '<img class="imagem" src="%s" alt="">' % html.escape(nome), nome
    b64 = base64.b64encode(dados).decode()
    tipo = "png" if caminho.lower().endswith(".png") else "jpeg"
    uri = "data:image/%s;base64,%s" % (tipo, b64)
    return '<img class="imagem" src="%s" alt="">' % uri, uri


def gerar(dados, saida="ponte.html"):
    """Escreve a ponte e devolve o caminho."""
    lang = (dados.get("lang") or "pt").lower()
    paleta = dados.get("paleta") or {}
    imagem_html, og = _embutir_imagem(dados.get("imagem"))
    selo = (dados.get("selo") or "").strip()

    conteudo = MODELO.format(
        lang=html.escape(lang),
        dir="rtl" if lang in RTL else "ltr",
        fundo=paleta.get("fundo", "#0E1B2C"),
        destaque=paleta.get("destaque", "#C9A94E"),
        texto=paleta.get("texto", "#FFFFFF"),
        titulo=html.escape(dados.get("titulo", "")),
        promessa=html.escape(dados.get("promessa", "")),
        selo_html=('<span class="selo">%s</span>' % html.escape(selo)) if selo else "",
        imagem_html=imagem_html,
        og_imagem=html.escape(og[:100]) if og else "",
        link=html.escape(dados.get("link", "#"), quote=True),
        cta=html.escape(dados.get("cta", "Ver oferta")),
        aviso=html.escape(AVISO.get(lang, AVISO["pt"])),
    )
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    with open(saida, "w", encoding="utf-8") as f:
        f.write(conteudo)
    return saida
