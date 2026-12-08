#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vis.py — o propulsor VIS. Uma entrada, um pacote completo.

    python vis.py --nicho fitness --produto "Curso de Treino em Casa" \
                  --link "https://hotmart.com/..." --saida ./meu-vis

O que ele produz em ./meu-vis:
    criativos/   5 PNGs (um por arquétipo), nos formatos certos
    pontes/     1 HTML autossuficiente por produto
    pacote.json  texto pronto para Pinterest, Instagram e YouTube
    plano-30-dias.csv  o ciclo com tarefa, entrega e ferramenta
    LEIA-ME.md   o que fazer com cada arquivo

Não faz nenhuma chamada de rede. Não pede chave de API. Roda offline.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

# permite rodar de qualquer lugar
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from vis import criativo, pacote, plano, ponte  # noqa: E402

LEIAME = """# Pacote VIS — {produto}

Gerado pelo propulsor VIS. Nenhuma chamada de rede foi feita.

## O que tem aqui

| Pasta | O que é | O que fazer |
|---|---|---|
| `criativos/` | 5 imagens, uma por arquétipo | Subir no Pinterest, Instagram e YouTube |
| `pontes/` | Página pronta do produto | Publicar no GitHub Pages, Netlify ou abrir direto |
| `pacote.json` | Texto de cada canal, já no limite | Copiar e colar em cada canal |
| `plano-30-dias.csv` | O ciclo completo | Abrir na planilha e marcar o que fez |

## Ordem de uso

1. Abra `plano-30-dias.csv` e siga do dia 1.
2. Publique a ponte de `pontes/` (GitHub Pages é grátis).
3. Use `pacote.json` para copiar título e descrição de cada canal.
4. Suba o criativo correspondente de `criativos/`.
5. Volte ao CSV e marque o dia como feito.

## O que o VIS NÃO faz (de propósito)

Ele **não publica sozinho**. Publicar exige app aprovado em cada rede, e
isso não é gratuito nem imediato. O VIS entrega o pacote pronto; o ato de
postar é seu (ou de um conector que você já tenha autorizado).

## Aviso legal

Todo material com link de afiliado deve dizer que é afiliado. As pontes já
trazem esse aviso no rodapé. Não prometa resultado que o produto não
entrega: é o caminho mais rápido para a conta ser banida.
"""


def construir(nicho, produto, link, saida, marca="", lang="pt"):
    os.makedirs(saida, exist_ok=True)
    pasta_cri = os.path.join(saida, "criativos")
    pasta_pon = os.path.join(saida, "pontes")
    os.makedirs(pasta_cri, exist_ok=True)
    os.makedirs(pasta_pon, exist_ok=True)

    arq_principal = pacote.arquetipo_para(nicho)
    pac = pacote.montar(produto, nicho=nicho, lang=lang,
                        arquetipo=arq_principal, link=link, marca=marca)

    # 1) os 5 criativos, um por arquétipo
    gerados = []
    for arquetipo in pacote.ARQUETIPOS:
        dados = dict(pac["criativo"])
        dados["arquetipo"] = arquetipo
        p = pacote.MODELOS[arquetipo]
        dados["titulo"] = p["titulo"].format(p=produto, n=nicho)
        dados["subtitulo"] = p["descricao"].format(p=produto, n=nicho).split(".")[0] + "."
        dados["cta"] = p["cta"]
        dados["selo"] = p["selo"]
        # pin (Pinterest) e quadrado (Instagram) para o arquétipo principal
        arquivo = os.path.join(pasta_cri, "%02d-%s.png" % (
            pacote.ARQUETIPOS.index(arquetipo) + 1, arquetipo))
        criativo.gerar(dados, formato="pin", saida=arquivo)
        gerados.append(arquivo)

    # 2) a ponte, com o criativo principal
    caminho_ponte = os.path.join(pasta_pon, "index.html")
    ponte.gerar({
        "titulo": pac["criativo"]["titulo"],
        "promessa": pac["canais"]["instagram"]["descricao"],
        "cta": pac["criativo"]["cta"],
        "link": link,
        "selo": pac["criativo"]["selo"],
        "lang": lang,
    }, caminho_ponte)

    # 3) o pacote de publicação
    with open(os.path.join(saida, "pacote.json"), "w", encoding="utf-8") as f:
        json.dump(pac, f, ensure_ascii=False, indent=2)

    # 4) o plano de 30 dias
    dias = plano.gerar(nichos=[nicho])
    caminho_plano = os.path.join(saida, "plano-30-dias.csv")
    with open(caminho_plano, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dia", "semana", "fase", "tarefa", "entrega",
                    "ferramenta", "feito"])
        for d in dias:
            w.writerow([d["dia"], d["semana"], d["fase"], d["tarefa"],
                        d["entrega"], d["ferramenta"], ""])

    # 5) o leia-me
    with open(os.path.join(saida, "LEIA-ME.md"), "w", encoding="utf-8") as f:
        f.write(LEIAME.format(produto=produto))

    return {"criativos": gerados, "ponte": caminho_ponte,
            "pacote": os.path.join(saida, "pacote.json"),
            "plano": caminho_plano}


def main():
    ap = argparse.ArgumentParser(description="Propulsor VIS")
    ap.add_argument("--nicho", default="padrao")
    ap.add_argument("--produto", required=True)
    ap.add_argument("--link", default="")
    ap.add_argument("--saida", default="vis-saida")
    ap.add_argument("--marca", default="")
    ap.add_argument("--lang", default="pt")
    a = ap.parse_args()

    r = construir(a.nicho, a.produto, a.link, a.saida, marca=a.marca, lang=a.lang)
    print("VIS pronto em:", os.path.abspath(a.saida))
    print("  criativos:", len(r["criativos"]))
    print("  ponte    :", r["ponte"])
    print("  pacote   :", r["pacote"])
    print("  plano    :", r["plano"])


if __name__ == "__main__":
    main()
