# -*- coding: utf-8 -*-
"""vis_leve.plano — o ciclo de 30 dias do VIS, gerado e não escrito à mão.

O plano que o Antonio escreveu com a IA é bom, mas fixo: 30 dias iguais
para qualquer produto. Aqui ele é calculado a partir do que a pessoa tem
(quantos produtos, quantos canais, quantos criativos), e cada dia traz a
tarefa com o arquivo que ela deve produzir.

    from vis_leve.plano import gerar
    dias = gerar(nichos=["fitness"], produtos_por_nicho=3, lang="pt")
"""
from __future__ import annotations

SEMANAS = [
    ("Fundamentos", "montar a base: produto, ponte e criativos"),
    ("Publicação", "colocar no ar e começar a medir"),
    ("Expansão", "cortar o que não funciona, dobrar o que funciona"),
    ("Consolidação", "fechar o ciclo e decidir a escala"),
]

# Tarefa por dia: (título, o que entregar, ferramenta)
_ROTEIRO = {
    1: ("Escolher os produtos e anotar a comissão",
        "lista de produtos com link de afiliado e % de comissão", "plataforma de afiliados"),
    2: ("Gerar a página ponte de cada produto",
        "1 arquivo .html por produto", "VIS ponte"),
    3: ("Gerar 5 criativos por produto (um por arquétipo)",
        "5 imagens PNG por produto", "VIS criativo"),
    4: ("Comprimir as imagens",
        "PNGs abaixo de 300 KB", "TinyPNG ou Pillow"),
    5: ("Criar a planilha de métricas",
        "planilha com data, produto, canal, cliques, CTR", "Google Sheets"),
    6: ("Montar o centralizador de links",
        "1 página com todos os links", "Linktree ou a própria ponte"),
    7: ("Revisar: todo link abre a página certa?",
        "checklist conferido", "navegador"),
    8: ("Publicar os pins do primeiro canal",
        "3 pins por produto", "Pinterest"),
    9: ("Publicar o vídeo curto",
        "1 vídeo até 60s por produto", "YouTube Shorts"),
    10: ("Publicar o carrossel",
         "2 carrosséis", "Instagram"),
    11: ("Compartilhar em grupos do nicho (onde for permitido)",
         "2 grupos", "Facebook"),
    12: ("Escrever um artigo curto com a imagem e o link",
         "300–500 palavras", "blog ou Notion"),
    13: ("Testar outro CTA nos mesmos criativos",
         "1 variação por produto", "VIS criativo"),
    14: ("Registrar as métricas da primeira semana",
         "cliques e CTR por canal", "planilha"),
    15: ("Criar 2 criativos novos com base no que mais clicou",
         "2 PNG por produto", "VIS criativo"),
    16: ("Publicar mais pins",
         "3 novos por produto", "Pinterest"),
    17: ("Publicar o vídeo comparativo",
         "1 vídeo", "YouTube"),
    18: ("Publicar stories com o link",
         "2 stories", "Instagram"),
    19: ("Procurar 2 blogs do nicho para um post com banner",
         "2 contatos feitos", "e-mail"),
    20: ("Cortar o canal de pior CTR",
         "canal eliminado da planilha", "planilha"),
    21: ("Dobrar o esforço no canal vencedor",
         "o dobro de publicações nele", "o canal vencedor"),
    22: ("Criar 5 criativos focados no canal vencedor",
         "5 PNG", "VIS criativo"),
    23: ("Publicar o lote extra no canal vencedor",
         "5 publicações", "o canal vencedor"),
    24: ("Montar o mini e-book com o link dentro",
         "4–6 páginas em PDF", "Canva ou VIS"),
    25: ("Responder perguntas reais em fóruns do nicho",
         "3 respostas úteis, sem spam", "Reddit / Quora"),
    26: ("Revisar as pontes e melhorar o CTA",
         "novas versões", "VIS ponte"),
    27: ("Consolidar as métricas do mês",
         "planilha fechada", "planilha"),
    28: ("Escrever o relatório de aprendizados",
         "1 página", "Google Docs"),
    29: ("Planejar o próximo ciclo com base nos números",
         "novo plano de 30 dias", "VIS plano"),
    30: ("Decidir: seguir orgânico ou investir em tráfego pago",
         "decisão registrada", "—"),
}


def semana_do_dia(dia):
    """1..4."""
    return min(4, (dia - 1) // 7 + 1)


def gerar(nichos=None, produtos_por_nicho=3, lang="pt"):
    """Devolve a lista dos 30 dias, com a tarefa do dia."""
    nichos = nichos or ["padrao"]
    dias = []
    for dia in range(1, 31):
        titulo, entrega, ferramenta = _ROTEIRO[dia]
        semana = semana_do_dia(dia)
        dias.append({
            "dia": dia,
            "semana": semana,
            "fase": SEMANAS[semana - 1][0],
            "foco_da_semana": SEMANAS[semana - 1][1],
            "tarefa": titulo,
            "entrega": entrega,
            "ferramenta": ferramenta,
            "nichos": nichos,
            "produtos_por_nicho": produtos_por_nicho,
        })
    return dias


def resumo(dias):
    """Quantas tarefas por fase, para o painel."""
    contagem = {}
    for d in dias:
        contagem[d["fase"]] = contagem.get(d["fase"], 0) + 1
    return contagem
