# -*- coding: utf-8 -*-
"""vis_leve.alcance — quantas publicações para chegar a X cliques, e quanto isso rende.

O VIS promete ser honesto. Este módulo existe para não vender sonho: dá o
número com as premissas à vista, para a pessoa ver de onde vem e ajustar.

    from vis.alcance import projetar
    projetar(cliques_alvo=1000, nicho="fitness")

PREMISSAS — todas conservadoras e todas visíveis
------------------------------------------------
- CTR (clique por visualização) de imagem de oferta em rede social fica
  tipicamente entre 0,5% e 2%. Usamos o PISO por padrão.
- Alcance orgânico por publicação em conta nova é baixo: 100–300 contas.
  Nenhum canal entrega milhares a quem ainda não tem seguidor.
- Publicação não é acumulativa: post antigo morre. O alcance do mês vem
  do volume DO MÊS.

Nada aqui é garantia. É aritmética com premissa declarada.
"""
from __future__ import annotations

# Alcance por publicação, conservador, conta sem seguidor.
# Estes números são de trabalho de campo, não de promessa de plataforma.
ALCANCE_POR_POST = {
    "pinterest": 120,      # imagem com busca: melhor alcance frio
    "instagram": 90,
    "youtube": 80,         # Shorts novo sem inscrito
    "tiktok": 150,         # distribuição fria mais generosa
    "facebook": 70,        # depende do grupo
    "linkedin": 60,
    "x": 50,
    "threads": 45,
    "reddit": 200,         # se a comunidade aceitar
    "quora": 40,
    "tumblr": 55,
    "blogger": 20,         # cresce com o tempo, via Google
    "telegram": 60,
    "whatsapp": 80,        # a mais forte no começo: é sua rede
    "vk": 90,
}

# CTR de piso (clique por visualização). O topo serve para comparação.
CTR_MIN = 0.005            # 0,5%
CTR_MAX = 0.02             # 2,0%

# conversão de clique em venda: conservador para afiliado
CONVERSAO_MIN = 0.01       # 1%
CONVERSAO_MAX = 0.03       # 3%


def _post_por_dia(canais, posts_por_canal_dia):
    """Alcance somado de um dia de publicação."""
    total = 0
    for canal in canais:
        total += ALCANCE_POR_POST.get(canal, 60) * posts_por_canal_dia
    return total


def projetar(cliques_alvo=1000, canais=None, posts_por_canal_dia=1,
             ctr=CTR_MIN, conversao=CONVERSAO_MIN, ticket=200.0,
             comissao=0.40):
    """Quantos dias e quantas publicações para atingir os cliques alvo.

    Devolve o número honesto, não o número bonito.
    """
    canais = canais or ["pinterest", "instagram", "youtube", "whatsapp"]
    alcance_dia = _post_por_dia(canais, posts_por_canal_dia)
    cliques_dia = alcance_dia * ctr
    if cliques_dia <= 0:
        raise ValueError("premissas nulas: nao da para projetar")
    dias = cliques_alvo / cliques_dia
    publicacoes = dias * len(canais) * posts_por_canal_dia

    vendas = cliques_alvo * conversao
    receita_bruta = vendas * ticket
    comissao_afiliado = receita_bruta * comissao
    devido_vis = receita_bruta * 0.01           # 1% do valor da venda — cláusula 4.1

    return {
        "premissas": {
            "canais": canais,
            "posts_por_canal_por_dia": posts_por_canal_dia,
            "ctr": ctr,
            "conversao": conversao,
            "ticket": ticket,
            "comissao_afiliado": comissao,
        },
        "alcance_por_dia": alcance_dia,
        "cliques_por_dia": round(cliques_dia, 1),
        "cliques_alvo": cliques_alvo,
        "dias_necessarios": round(dias, 1),
        "publicacoes_necessarias": round(publicacoes),
        "vendas_estimadas": round(vendas, 1),
        "receita_bruta": round(receita_bruta, 2),
        "ganho_do_afiliado": round(comissao_afiliado, 2),
        "devido_ao_vis": round(devido_vis, 2),
        "aviso": ("Estimativa com premissas conservadoras. Nao e garantia: "
                  "depende do produto, do publico e da constancia."),
    }


def comparar(cliques_alvo=1000, canais=None, **kw):
    """Dois cenários: piso e topo das premissas, lado a lado."""
    return {
        "conservador": projetar(cliques_alvo, canais, ctr=CTR_MIN,
                                conversao=CONVERSAO_MIN, **kw),
        "otimista": projetar(cliques_alvo, canais, ctr=CTR_MAX,
                             conversao=CONVERSAO_MAX, **kw),
    }
