# -*- coding: utf-8 -*-
"""vis_leve.evento — o formato do evento de venda e o token semanal.

DOIS PROBLEMAS QUE ESTE MÓDULO RESOLVE
--------------------------------------
1. **O código não pode sair do navegador.** Hoje o link marcado carrega
   `?vis=<codigo>`; quem copiar o link descobre o código do aderente e
   pode emitir token em nome dele. Aqui o link leva um *token* derivado,
   que muda toda semana e não revela o código: HMAC(segredo, codigo|semana).

2. **O evento precisa de formato fixo** para o VIS e o apurador (o
   Sistemas/Skip) não inventarem campos diferentes. Um dicionário único,
   validado na entrada, com uma versão. Campo novo = versão nova.

O QUE ESTE MÓDULO **NÃO** FAZ
-----------------------------
Não faz chamada de rede, não consulta plataforma de afiliado e não
guarda o segredo no repositório. O segredo vem de variável de ambiente
(`VIS_SEGREDO`); sem ela, `token_da_semana` recusa em vez de usar um
padrão fraco.

    from vis_leve.evento import Token, Evento
    t = Token("meu-segredo")
    tok = t.da_semana("abc123")            # o que vai no link
    t.verificar(tok, "abc123")             # True na semana corrente
    e = Evento(codigo="abc123", pedido="P-9", valor=497.0, moeda="BRL",
               data="2026-12-11", efetivada=True)
    e.para_registro()                      # dict com a versão do formato
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
from datetime import date, datetime

from . import rotacao

VERSAO_EVENTO = "1.0"

# Moedas que o VIS aceita no evento. Lista fechada de propósito: moeda
# desconhecida vira erro na entrada, não um número errado na apuração.
MOEDAS = ("BRL", "USD", "EUR", "GBP", "JPY", "CNY", "AED", "ILS", "MXN",
          "CAD", "AUD", "CHF", "INR", "RUB")

# Uma venda de produto digital não tem frete; estes campos existem para
# que a cláusula 4.5 (o que NÃO incide) seja aplicável sem discussão.
CAMPOS_INCIDENCIA = ("frete", "imposto", "comissao_terceiro", "servico_avulso")


class ErroDeEvento(ValueError):
    """Evento inválido. A mensagem diz o campo, para não adivinhar."""


class Token:
    """Token semanal derivado do código, sem expor o código no link.

    O código do aderente NUNCA vai na URL. O que vai é
    HMAC-SHA256(segredo, "<codigo>|<semana>") truncado em 16 hex. O
    servidor recalcula com o código que ele já tem e confere. Token de
    uma semana não vale na seguinte, então um link vazado morre em 7 dias
    e não serve para forjar venda de outro aderente.

    Truncar em 16 hex (64 bits) é suficiente aqui: não há segredo a
    recuperar por força bruta em 7 dias, e o token não é senha — é
    identificador de origem.
    """

    TAMANHO = 16

    def __init__(self, segredo=None):
        segredo = segredo if segredo is not None else os.environ.get("VIS_SEGREDO")
        if not segredo or len(str(segredo)) < 16:
            raise ErroDeEvento(
                "VIS_SEGREDO ausente ou curto (minimo 16 caracteres). "
                "Sem segredo nao ha token: recusar e melhor que usar padrao fraco.")
        self._segredo = str(segredo).encode("utf-8")

    def _hmac(self, codigo, semana):
        bruto = "%s|%s" % (codigo, semana)
        return hmac.new(self._segredo, bruto.encode("utf-8"),
                        hashlib.sha256).hexdigest()[:self.TAMANHO]

    def da_semana(self, codigo, d=None):
        """Token do aderente para a semana de `d`."""
        if not (codigo or "").strip():
            raise ErroDeEvento("codigo vazio nao gera token")
        return self._hmac(codigo.strip(), rotacao.chave_semana(d))

    def verificar(self, token, codigo, d=None, tolerancia=1):
        """True se o token é deste aderente nesta semana.

        `tolerancia` aceita a semana anterior: quem clica num link de
        domingo à noite e compra na segunda não pode cair num link
        "inválido". Duas semanas é o limite — além disso o link antigo
        já não deve vender.
        """
        if not token or not codigo:
            return False
        atual = self.da_semana(codigo, d)
        if hmac.compare_digest(str(token), atual):
            return True
        if tolerancia:
            anterior = self.da_semana(codigo, _menos_semanas(d, tolerancia))
            if hmac.compare_digest(str(token), anterior):
                return True
        return False


def _menos_semanas(d, n):
    from datetime import timedelta
    return (d or date.today()) - timedelta(weeks=n)


def _data_iso(texto):
    """Aceita 2026-12-11 e 11/12/2026; devolve date. Não inventa."

    O erro mais caro do projeto foi data sem barra (05081966) virando
    "month must be in 1..12". Aqui a data é conferida na entrada, com a
    mensagem certa.
    """
    texto = str(texto or "").strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            pass
    raise ErroDeEvento("data invalida: %r (use AAAA-MM-DD ou DD/MM/AAAA)" % texto)


def _valor(v):
    """Valor em centavos, como inteiro. Float em dinheiro é erro de conta."""
    if isinstance(v, bool):
        raise ErroDeEvento("valor nao pode ser booleano")
    try:
        centavos = int(round(float(v) * 100))
    except (TypeError, ValueError):
        raise ErroDeEvento("valor nao numerico: %r" % (v,))
    if centavos < 0:
        raise ErroDeEvento("valor negativo nao e venda: %r" % (v,))
    return centavos


class Evento:
    """Uma venda, no formato único que o VIS e o apurador trocam.

    Campos obrigatórios: codigo, pedido, valor, moeda, data.
    Opcionais: efetivada (padrão False — nada é devido antes de ser
    efetivada, cláusula 4.2), estornada, e os de incidência da 4.5.
    """

    def __init__(self, codigo, pedido, valor, moeda="BRL", data=None,
                 efetivada=False, estornada=False, frete=0, imposto=0,
                 comissao_terceiro=0, servico_avulso=0, origem=""):
        self.codigo = str(codigo or "").strip()
        if not self.codigo:
            raise ErroDeEvento("codigo do aderente e obrigatorio")
        self.pedido = str(pedido or "").strip()
        if not self.pedido:
            # Pedido vazio impede estorno (cláusula 4.6): a venda não tem
            # como ser casada depois. Recusar é mais barato que perder.
            raise ErroDeEvento("pedido e obrigatorio: sem ele nao ha estorno")
        self.moeda = str(moeda or "BRL").upper().strip()
        if self.moeda not in MOEDAS:
            raise ErroDeEvento("moeda desconhecida: %r (aceitas: %s)"
                               % (moeda, ", ".join(MOEDAS)))
        self.valor_centavos = _valor(valor)
        # `data or hoje` engolia a string vazia e datava a venda hoje: uma
        # venda sem data nao pode cair numa semana por acidente. Só None
        # recebe a data de hoje.
        self.data = _data_iso(date.today().isoformat() if data is None else data)
        self.efetivada = bool(efetivada)
        self.estornada = bool(estornada)
        self.frete = _valor(frete)
        self.imposto = _valor(imposto)
        self.comissao_terceiro = _valor(comissao_terceiro)
        self.servico_avulso = _valor(servico_avulso)
        self.origem = str(origem or "")

    # ---------------------------------------------------------- contas
    @property
    def base_centavos(self):
        """Base do 1%: a venda menos o que a cláusula 4.5 exclui."""
        return max(0, self.valor_centavos - self.frete - self.imposto
                   - self.comissao_terceiro - self.servico_avulso)

    @property
    def conta(self):
        """Só venda efetivada e não estornada entra na apuração (4.2, 4.3)."""
        return self.efetivada and not self.estornada

    def devido_centavos(self, percentual=0.01):
        """O 1% em centavos, arredondado para baixo na apuração mensal."""
        if not self.conta:
            return 0
        return int(round(self.base_centavos * percentual))

    # ---------------------------------------------------------- formato
    def para_registro(self):
        """O dict que vai no banco e no arquivo de troca. Versionado."""
        return {
            "versao": VERSAO_EVENTO,
            "codigo": self.codigo,
            "pedido": self.pedido,
            "valor_centavos": self.valor_centavos,
            "base_centavos": self.base_centavos,
            "moeda": self.moeda,
            "data": self.data.isoformat(),
            "semana": rotacao.chave_semana(self.data),
            "efetivada": self.efetivada,
            "estornada": self.estornada,
            "incidencia": {
                "frete_centavos": self.frete,
                "imposto_centavos": self.imposto,
                "comissao_terceiro_centavos": self.comissao_terceiro,
                "servico_avulso_centavos": self.servico_avulso,
            },
            "devido_centavos": self.devido_centavos(),
            "origem": self.origem,
        }

    @classmethod
    def de_registro(cls, d):
        """Volta do dict. Recusa versão desconhecida em vez de adivinhar."""
        versao = str(d.get("versao", ""))
        if versao != VERSAO_EVENTO:
            raise ErroDeEvento("versao de evento nao suportada: %r" % versao)
        inc = d.get("incidencia") or {}
        return cls(
            codigo=d.get("codigo"), pedido=d.get("pedido"),
            valor=(d.get("valor_centavos") or 0) / 100.0,
            moeda=d.get("moeda", "BRL"), data=d.get("data"),
            efetivada=d.get("efetivada"), estornada=d.get("estornada"),
            frete=(inc.get("frete_centavos") or 0) / 100.0,
            imposto=(inc.get("imposto_centavos") or 0) / 100.0,
            comissao_terceiro=(inc.get("comissao_terceiro_centavos") or 0) / 100.0,
            servico_avulso=(inc.get("servico_avulso_centavos") or 0) / 100.0,
            origem=d.get("origem", ""),
        )


REGEX_PEDIDO = re.compile(r"^[A-Za-z0-9._:-]{1,64}$")
