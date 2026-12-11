# -*- coding: utf-8 -*-
"""vis_leve.pacote — monta o pacote de publicação para cada canal.

Este módulo é o coração da decisão de arquitetura: o VIS NÃO posta.
Ele entrega pronto o que o humano (ou um conector autorizado) precisa:
texto no limite de cada canal, formato de imagem certo, horário e link.

    from vis_leve.pacote import montar
    p = montar(produto, nicho="fitness", lang="pt")
    p["pinterest"]  -> {"titulo": "...", "descricao": "...", "formato": "pin"}
"""
from __future__ import annotations

# Limites reais de cada canal (documentação pública).
# Passar do limite faz o canal CORTAR o texto silenciosamente.
# "conta" = o que é preciso para publicar pelo NAVEGADOR, sem API.
LIMITES = {
    "pinterest":  {"titulo": 100,  "descricao": 500,   "formato": "pin",
                   "melhor_horario": "08h-10h", "conta": "gratuita",
                   "obs": "melhor canal para imagem; tem busca"},
    "instagram":  {"titulo": 125,  "descricao": 2200,  "formato": "quadrado",
                   "melhor_horario": "18h-21h", "conta": "gratuita",
                   "obs": "carrossel e stories"},
    "youtube":    {"titulo": 100,  "descricao": 5000,  "formato": "banner",
                   "melhor_horario": "12h-14h", "conta": "gratuita",
                   "obs": "Shorts; busca forte"},
    "tiktok":     {"titulo": 100,  "descricao": 2200,  "formato": "quadrado",
                   "melhor_horario": "19h-22h", "conta": "gratuita",
                   "obs": "video vertical"},
    "facebook":   {"titulo": 120,  "descricao": 2000,  "formato": "banner",
                   "melhor_horario": "09h-11h", "conta": "gratuita",
                   "obs": "grupos do nicho; respeitar regras"},
    "linkedin":   {"titulo": 150,  "descricao": 3000,  "formato": "banner",
                   "melhor_horario": "08h-10h", "conta": "gratuita",
                   "obs": "B2B, servico e consultoria"},
    "x":          {"titulo": 100,  "descricao": 280,   "formato": "banner",
                   "melhor_horario": "12h-15h", "conta": "gratuita",
                   "obs": "texto curto, alcance rapido"},
    "threads":    {"titulo": 100,  "descricao": 500,   "formato": "quadrado",
                   "melhor_horario": "18h-21h", "conta": "gratuita",
                   "obs": "ligado ao Instagram"},
    "reddit":     {"titulo": 300,  "descricao": 1000,  "formato": "banner",
                   "melhor_horario": "10h-13h", "conta": "gratuita",
                   "obs": "exige participacao real, sem spam"},
    "quora":      {"titulo": 300,  "descricao": 1500,  "formato": "banner",
                   "melhor_horario": "09h-12h", "conta": "gratuita",
                   "obs": "pergunta e resposta"},
    "tumblr":     {"titulo": 200,  "descricao": 1000,  "formato": "pin",
                   "melhor_horario": "20h-23h", "conta": "gratuita",
                   "obs": "reblog, alcance barato"},
    "blogger":    {"titulo": 150,  "descricao": 8000,  "formato": "banner",
                   "melhor_horario": "08h-10h", "conta": "gratuita",
                   "obs": "indexa no Google"},
    "telegram":   {"titulo": 100,  "descricao": 1024,  "formato": "banner",
                   "melhor_horario": "19h-21h", "conta": "gratuita",
                   "obs": "canais de nicho"},
    "whatsapp":   {"titulo": 100,  "descricao": 700,   "formato": "quadrado",
                   "melhor_horario": "12h-14h", "conta": "gratuita",
                   "obs": "status e canais"},
    "vk":         {"titulo": 120,  "descricao": 2000,  "formato": "banner",
                   "melhor_horario": "18h-21h", "conta": "gratuita",
                   "obs": "Rússia e CEI"},
}

# Arquétipo por nicho: qual gatilho costuma funcionar primeiro.
# Isto é heurística, não lei. O plano de 30 dias testa os cinco.
ARQUETIPO_POR_NICHO = {
    "fitness": "prova",
    "saude": "prova",
    "beleza": "prova",
    "financas": "beneficio",
    "dinheiro": "beneficio",
    "marketing": "autoridade",
    "tecnologia": "beneficio",
    "educacao": "autoridade",
    "idiomas": "beneficio",
    "casa": "oferta",
    "pets": "prova",
    "padrao": "oferta",
}

from . import textos

ARQUETIPOS = textos.ARQUETIPOS


def _cortar(texto, limite):
    """Corta no limite do canal, sem cortar palavra no meio."""
    if len(texto) <= limite:
        return texto
    corte = texto[:limite]
    if " " in corte:
        corte = corte[:corte.rfind(" ")]
    return corte.rstrip(" ,.;") + "…"


def arquetipo_para(nicho):
    """Gatilho RECOMENDADO para o nicho — o ponto de partida da rotação.

    Ele sozinho é estático: usado todo dia, entrega o mesmo material toda
    semana. Quem escolhe o arquétipo do pacote é `arquetipo_da_semana`.
    """
    return ARQUETIPO_POR_NICHO.get((nicho or "").lower().strip(),
                                   ARQUETIPO_POR_NICHO["padrao"])


def montar(produto, nicho="padrao", lang="pt", arquetipo=None,
           link="", marca="", semana=None):
    """Devolve o pacote completo, canal por canal.

    Sem `arquetipo` explícito, o pacote é o DA SEMANA: a rotação de
    `rotacao.py` parte do arquétipo recomendado do nicho e avança um
    degrau por semana. Sem isso, a semana 2 saía idêntica à semana 1.
    """
    p = (produto or "o produto").strip()
    if arquetipo:
        arq = arquetipo.lower()
    else:
        from . import rotacao          # import tardio: rotacao importa este módulo
        arq = rotacao.arquetipo_da_semana(nicho, semana)
    # textos por idioma (14), não tradução automática: CTA erra o tom
    m = textos.montar(arq, p, nicho, lang)
    titulo, descricao = m["titulo"], m["descricao"]
    pacote = {
        "produto": p,
        "nicho": nicho,
        "arquetipo": arq,
        "link": link,
        "aviso_afiliado": ("Contém link de afiliado. A compra acontece na "
                           "página oficial do produtor."),
        "canais": {},
    }
    for canal, limite in LIMITES.items():
        pacote["canais"][canal] = {
            "titulo": _cortar(titulo, limite["titulo"]),
            "descricao": _cortar(descricao, limite["descricao"]),
            "formato_imagem": limite["formato"],
            "melhor_horario": limite["melhor_horario"],
            "link": link,
        }
    pacote["idioma"] = lang
    # a semana que produziu este material: o aderente precisa saber QUAL
    # semana ele está pagando, senão a cobrança semanal não é auditável.
    from . import rotacao as _rotacao
    pacote["semana"] = _rotacao.chave_semana(semana)
    pacote["criativo"] = {
        "titulo": m["titulo"],
        "subtitulo": m["descricao"].split(".")[0] + ".",
        "cta": m["cta"],
        "selo": m["selo"],
        "arquetipo": arq,
        "rodape": marca,
    }
    return pacote
