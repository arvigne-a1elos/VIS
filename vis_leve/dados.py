# -*- coding: utf-8 -*-
"""vis_leve.dados — o JSON que o navegador consome.

Um arquivo só, estático, sem segredo dentro. Ele carrega o que o cliente
leve precisa saber e nada mais:

    textos        {idioma: {arquétipo: {titulo, descricao, cta, selo}}}
    ui            {idioma: {rótulo: texto}}        — painel
    limites       {canal: {titulo, descricao, formato, melhor_horario}}
    arquetipo_por_nicho   {nicho: arquétipo}
    alcance       {canal: contas por publicação}
    ctr           [piso, topo]
    conversao     [piso, topo]
    plano30       [30 itens]  — o roteiro do mês

Gerar depois de mudar texto, canal ou premissa:

    python -m vis_leve.dados > docs/vis-leve.json
"""
from __future__ import annotations

import json
import sys

from . import alcance, pacote, plano, ui
from . import textos as _textos


def montar():
    return {
        "versao": "1.0.0",
        "gerado_em": __import__("datetime").date.today().isoformat(),
        "textos": _textos.TEXTOS,
        "ui": ui.UI,
        "limites": pacote.LIMITES,
        "arquetipos": _textos.ARQUETIPOS,
        "arquetipo_por_nicho": pacote.ARQUETIPO_POR_NICHO,
        "alcance": alcance.ALCANCE_POR_POST,
        "ctr": [alcance.CTR_MIN, alcance.CTR_MAX],
        "conversao": [alcance.CONVERSAO_MIN, alcance.CONVERSAO_MAX],
        "plano30": [
            {"dia": d["dia"], "fase": d["fase"], "tarefa": d["tarefa"],
             "entrega": d["entrega"], "ferramenta": d["ferramenta"]}
            for d in plano.gerar()
        ],
    }


def main():
    json.dump(montar(), sys.stdout, ensure_ascii=False, separators=(",", ":"))
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
