# -*- coding: utf-8 -*-
"""vis.pacote — monta o pacote de publicação para cada canal.

Este módulo é o coração da decisão de arquitetura: o VIS NÃO posta.
Ele entrega pronto o que o humano (ou um conector autorizado) precisa:
texto no limite de cada canal, formato de imagem certo, horário e link.

    from vis.pacote import montar
    p = montar(produto, nicho="fitness", lang="pt")
    p["pinterest"]  -> {"titulo": "...", "descricao": "...", "formato": "pin"}
"""
from __future__ import annotations

# Limites reais de cada canal (verificados na documentação pública).
# Passar do limite faz o canal CORTAR o texto silenciosamente.
LIMITES = {
    "pinterest": {"titulo": 100, "descricao": 500, "formato": "pin",
                  "melhor_horario": "08h-10h"},
    "instagram": {"titulo": 125, "descricao": 2200, "formato": "quadrado",
                  "melhor_horario": "18h-21h"},
    "youtube":   {"titulo": 100, "descricao": 5000, "formato": "banner",
                  "melhor_horario": "12h-14h"},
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

ARQUETIPOS = ["oferta", "prova", "urgencia", "beneficio", "autoridade"]

# Modelos de texto por arquétipo. {p} = produto, {n} = nicho.
MODELOS = {
    "oferta": {
        "titulo": "Desconto em {p} — oferta de hoje",
        "descricao": "{p} com condição especial. Compare antes de decidir: "
                     "a página oficial mostra preço, garantia e prazo. "
                     "Oferta por tempo limitado.",
        "cta": "Ver oferta",
        "selo": "OFERTA",
    },
    "prova": {
        "titulo": "{p}: quem já usou conta como foi",
        "descricao": "Avaliações reais de {p}. Veja o que dizem antes de "
                     "comprar e confira a garantia na página oficial.",
        "cta": "Ver avaliações",
        "selo": "PROVA REAL",
    },
    "urgencia": {
        "titulo": "{p}: últimas vagas desta condição",
        "descricao": "A condição atual de {p} tem prazo. Se o link ainda "
                     "abrir a oferta, ela existe; se fechar, acabou.",
        "cta": "Aproveitar agora",
        "selo": "ÚLTIMAS VAGAS",
    },
    "beneficio": {
        "titulo": "O que {p} resolve — em uma frase",
        "descricao": "O benefício direto de {p}, sem rodeio. Confira se "
                     "serve ao seu caso na página oficial antes de comprar.",
        "cta": "Entender o benefício",
        "selo": "BENEFÍCIO",
    },
    "autoridade": {
        "titulo": "{p}: produto oficial, compra segura",
        "descricao": "{p} vendido na plataforma oficial, com garantia do "
                     "produtor. Sem intermediário, sem link duvidoso.",
        "cta": "Comprar com segurança",
        "selo": "OFICIAL",
    },
}


def _cortar(texto, limite):
    """Corta no limite do canal, sem cortar palavra no meio."""
    if len(texto) <= limite:
        return texto
    corte = texto[:limite]
    if " " in corte:
        corte = corte[:corte.rfind(" ")]
    return corte.rstrip(" ,.;") + "…"


def arquetipo_para(nicho):
    """Gatilho que costuma funcionar primeiro naquele nicho."""
    return ARQUETIPO_POR_NICHO.get((nicho or "").lower().strip(),
                                   ARQUETIPO_POR_NICHO["padrao"])


def montar(produto, nicho="padrao", lang="pt", arquetipo=None,
           link="", marca=""):
    """Devolve o pacote completo, canal por canal."""
    p = (produto or "o produto").strip()
    arq = (arquetipo or arquetipo_para(nicho)).lower()
    modelo = MODELOS.get(arq, MODELOS["oferta"])

    titulo = modelo["titulo"].format(p=p, n=nicho)
    descricao = modelo["descricao"].format(p=p, n=nicho)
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
    pacote["criativo"] = {
        "titulo": titulo,
        "subtitulo": descricao.split(".")[0] + ".",
        "cta": modelo["cta"],
        "selo": modelo["selo"],
        "arquetipo": arq,
        "rodape": marca,
    }
    return pacote
