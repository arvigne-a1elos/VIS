# -*- coding: utf-8 -*-
"""vis_leve.cofre — duas travas que o VIS precisa antes de cobrar.

Medido em produção em 11/12/2026, não é hipótese:

1. **`/api/vis/declarar` aceita POST sem chave.** A rota só exige
   `chave` quando `VIS_ADMIN` está definida, e ela **não está** nas
   variáveis do Render. Resultado: qualquer pessoa declara "R$ 99.999"
   em nome de qualquer aderente — ou "zero", que é certidão negativa
   falsa. Testei: `POST /api/vis/declarar?aderente=X&valor=99999` devolve
   `{"ok": true}` sem chave nenhuma.

2. **A declaração vive em SQLite no Render Free.** `VIS_DB` não está
   definida, então vale o padrão `vis_aderentes.db` no disco do
   contêiner. O Render Free **não tem disco persistente** e reinicia
   sozinho (dorme após minutos sem acesso). Cada reinício apaga as
   declarações. Testado: declarei a semana 2026-W49 e, minutos depois, a
   situação voltou a dizer `declaradas: []`.

Este módulo não resolve a arquitetura (onde guardar é do Sistemas);
ele fecha a entrada e obriga quem monta o servidor a decidir de forma
explícita, em vez de cair num padrão silencioso e errado.

    from vis_leve.cofre import exigir_chave, exigir_armazenamento
    exigir_chave(chave_recebida)          # 403 se não houver segredo
    exigir_armazenamento()                # recusa SQLite em produção
"""
from __future__ import annotations

import hmac
import os


class AcessoNegado(PermissionError):
    """403 — a ação não pode ser feita por quem pediu."""


class ConfiguracaoInvalida(RuntimeError):
    """O servidor está mal configurado. Não é culpa do cliente."""


def _segredo_chave():
    """O segredo que autoriza declarar em nome de alguém.

    Aceita `VIS_CHAVE` (nome novo) e `VIS_ADMIN` (o que já existia).
    Não há padrão: sem segredo, ninguém declara.
    """
    return (os.environ.get("VIS_CHAVE") or os.environ.get("VIS_ADMIN") or "").strip()


def exigir_chave(recebida):
    """Recusa a declaração sem a chave do aderente.

    Antes: `if os.getenv("VIS_ADMIN") and chave != ...` — com a variável
    ausente, a condição era False e a rota ficava ABERTA. A inversão é
    o ponto: **sem segredo configurado, a rota FECHA**, não abre.
    """
    segredo = _segredo_chave()
    if not segredo:
        raise AcessoNegado(
            "declaracao desativada: VIS_CHAVE (ou VIS_ADMIN) nao definida no "
            "servidor. Sem ela qualquer pessoa declararia em nome de outro "
            "aderente. Defina a variavel para ligar a rota.")
    if not recebida or not hmac.compare_digest(str(recebida), segredo):
        raise AcessoNegado("chave invalida")


def exigir_armazenamento(caminho=None, ambiente=None):
    """Recusa guardar declaração em SQLite quando está em produção.

    `AMBIENTE=producao` (ou `RENDER=true`, que o Render define sozinho)
    com banco SQLite é perda de dados garantida: o contêiner perde o
    disco ao reiniciar. Falhar no start é melhor que apagar a semana
    de alguém sem avisar.
    """
    ambiente = (ambiente or os.environ.get("AMBIENTE") or "").lower()
    no_render = bool(os.environ.get("RENDER"))
    producao = ambiente in ("producao", "production", "prod") or no_render
    caminho = caminho or os.environ.get("VIS_DB", "vis_aderentes.db")
    if producao and not caminho.startswith(("postgres", "postgresql", "sqlite:///")):
        raise ConfiguracaoInvalida(
            "armazenamento volatil: VIS_DB=%r e um arquivo local, e em "
            "producao o disco do container nao persiste (o Render Free "
            "reinicia e apaga). Aponte VIS_DB para o Postgres (DATABASE_URL) "
            "ou desligue a declaracao ate haver banco persistente." % caminho)
    return caminho
