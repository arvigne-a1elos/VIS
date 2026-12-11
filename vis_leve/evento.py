# -*- coding: utf-8 -*-
"""vis_leve.evento — o formato do evento de venda e o token semanal.

DOIS PROBLEMAS QUE ESTE MÓDULO RESOLVE
--------------------------------------
1. **O código não pode sair do navegador.** O link marcado leva um
   *token* derivado, que muda toda semana e não revela o código do
   aderente: HMAC(segredo, codigo|semana).

2. **O evento precisa de formato fixo** para o VIS e o apurador (Sistemas,
   no Skip 88856) não inventarem campos diferentes. Um dicionário único,
   validado na entrada, com versão. Campo novo = versão nova.

OS NOMES SÃO OS DO CONSUMIDOR
-----------------------------
O Sistemas declarou o que precisa ler: `codigo_afiliado`, `id_pedido`,
`valor_bruto`, `moeda`, `data_pagamento`, `status` (pago/estornado/
reembolsado) e `data_entrega`. São estes os nomes canônicos aqui. Os
nomes técnicos meus (`efetivada`, `base`, `semana`) são DERIVADOS e vão
junto, senão cada lado recalculasse a mesma coisa e as contas divergiriam.

Nada de evento circulou ainda (11/12/2026), então esta é a versão que se
congela: v1.0 com os nomes de quem consome.

O QUE ESTE MÓDULO **NÃO** FAZ
-----------------------------
Não faz chamada de rede, não consulta plataforma de afiliado e não
guarda o segredo no repositório. O segredo vem de variável de ambiente
(`VIS_SEGREDO`); sem ela, `Token` recusa em vez de usar padrão fraco.

    from vis_leve.evento import Token, Evento
    t = Token(os.environ["VIS_SEGREDO"])
    tok = t.da_semana("abc123")            # o que vai no link
    t.verificar(tok, "abc123")             # True na semana corrente
    e = Evento("abc123", "P-9", 497.00, "BRL", "11/12/2026",
               status="pago", data_entrega="12/12/2026")
    e.para_registro()
"""
from __future__ import annotations

import hashlib
import hmac
import os
from datetime import date, datetime, timedelta

from . import rotacao

VERSAO_EVENTO = "1.0"

# O ciclo de vida de uma venda. Substitui o par efetivada/estornada: dois
# booleanos permitiam estados impossíveis ("efetivada e estornada").
STATUS = ("pendente", "pago", "estornado", "reembolsado")

# Só estes entram na apuração, e só depois do prazo de reembolso.
STATUS_QUE_PODEM_CONTAR = ("pago",)

# Moedas que o VIS aceita. Lista fechada de propósito: moeda desconhecida
# vira erro na entrada, não um número errado na apuração.
MOEDAS = ("BRL", "USD", "EUR", "GBP", "JPY", "CNY", "AED", "ILS", "MXN",
          "CAD", "AUD", "CHF", "INR", "RUB")

# DOIS PRAZOS DIFERENTES, que é fácil confundir e caro misturar:
#
#   PRAZO_ENTREGA_DIAS_UTEIS — SLA do produtor: entregar em até 7 dias
#     ÚTEIS contados do pagamento. É obrigação de quem vende, não do
#     aderente, mas o aderente paga o preço da demora: venda sem entrega
#     não é efetivada e a semana dele fica sem receber.
#
#   PRAZO_REEMBOLSO_DIAS — Direito de arrependimento do CDC art. 49:
#     7 dias CORRIDOS contados da entrega. Só depois disso a venda é
#     efetivada (cláusula 4.2, alínea c).
#
# Contar dias úteis onde a lei conta dias corridos encurta o prazo do
# consumidor; contar corridos onde o contrato promete úteis cobra do
# produtor antes da hora. Por isso os dois são constantes separadas.
PRAZO_ENTREGA_DIAS_UTEIS = 7
PRAZO_REEMBOLSO_DIAS = 7


class ErroDeEvento(ValueError):
    """Evento inválido. A mensagem diz o campo, para não adivinhar."""


class Token:
    """Token semanal derivado do código, sem expor o código no link.

    O que vai na URL é HMAC-SHA256(segredo, "<codigo>|<semana>") truncado
    em 16 hex. O servidor recalcula com o código que já tem e confere.
    Token de uma semana não vale na seguinte, então link vazado morre em
    7 dias e não serve para forjar venda de outro aderente.

    16 hex (64 bits) basta: não há segredo a recuperar por força bruta em
    7 dias, e o token não é senha — é identificador de origem.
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
        "inválido". Duas semanas é o limite.
        """
        if not token or not codigo:
            return False
        if hmac.compare_digest(str(token), self.da_semana(codigo, d)):
            return True
        if tolerancia:
            anterior = self.da_semana(codigo, (d or date.today())
                                      - timedelta(weeks=tolerancia))
            if hmac.compare_digest(str(token), anterior):
                return True
        return False


def _data_iso(texto, campo="data"):
    """Aceita 2026-12-11 e 11/12/2026; devolve date. Não inventa.

    O erro mais caro do projeto foi data sem barra (05081966) virando
    "month must be in 1..12". Aqui a data é conferida na entrada.
    """
    texto = str(texto or "").strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            pass
    raise ErroDeEvento("%s invalida: %r (use AAAA-MM-DD ou DD/MM/AAAA)"
                       % (campo, texto))


def _centavos(v, campo="valor_bruto"):
    """Valor em centavos, inteiro. Float em dinheiro é erro de conta."""
    if isinstance(v, bool):
        raise ErroDeEvento("%s nao pode ser booleano" % campo)
    try:
        c = int(round(float(v) * 100))
    except (TypeError, ValueError):
        raise ErroDeEvento("%s nao numerico: %r" % (campo, v))
    if c < 0:
        raise ErroDeEvento("%s negativo: %r" % (campo, v))
    return c


class Evento:
    """Uma venda, no formato único que o VIS e o apurador trocam.

    Obrigatórios: codigo_afiliado, id_pedido, valor_bruto, moeda,
    data_pagamento quando `status` for "pago".
    Opcionais: data_entrega, os valores da cláusula 4.5 (o que NÃO
    incide) e `origem`.
    """

    def __init__(self, codigo_afiliado, id_pedido, valor_bruto, moeda="BRL",
                 data_pagamento=None, status="pendente", data_entrega=None,
                 frete=0, imposto=0, comissao_terceiro=0, servico_avulso=0,
                 origem="", percentual=0.01):
        self.codigo_afiliado = str(codigo_afiliado or "").strip()
        if not self.codigo_afiliado:
            raise ErroDeEvento("codigo_afiliado e obrigatorio")

        self.id_pedido = str(id_pedido or "").strip()
        if not self.id_pedido:
            # Sem pedido não há como estornar (cláusula 4.6): a venda não
            # pode ser casada depois. Recusar é mais barato que perder.
            raise ErroDeEvento("id_pedido e obrigatorio: sem ele nao ha estorno")

        self.moeda = str(moeda or "BRL").upper().strip()
        if self.moeda not in MOEDAS:
            raise ErroDeEvento("moeda desconhecida: %r (aceitas: %s)"
                               % (moeda, ", ".join(MOEDAS)))

        self.valor_bruto_centavos = _centavos(valor_bruto, "valor_bruto")

        self.status = str(status or "pendente").lower().strip()
        if self.status not in STATUS:
            raise ErroDeEvento("status desconhecido: %r (aceitos: %s)"
                               % (status, ", ".join(STATUS)))

        # Venda paga sem data de pagamento não entra em semana nenhuma:
        # cairia em "hoje" e em cima da semana errada.
        if self.status in ("pago", "estornado", "reembolsado"):
            self.data_pagamento = _data_iso(data_pagamento, "data_pagamento")
        else:
            self.data_pagamento = (_data_iso(data_pagamento, "data_pagamento")
                                   if data_pagamento else None)

        self.data_entrega = (_data_iso(data_entrega, "data_entrega")
                             if data_entrega else None)
        if (self.data_pagamento and self.data_entrega
                and self.data_entrega < self.data_pagamento):
            raise ErroDeEvento("data_entrega anterior ao data_pagamento")

        self.frete = _centavos(frete, "frete")
        self.imposto = _centavos(imposto, "imposto")
        self.comissao_terceiro = _centavos(comissao_terceiro, "comissao_terceiro")
        self.servico_avulso = _centavos(servico_avulso, "servico_avulso")
        self.origem = str(origem or "")
        self.percentual = float(percentual)

    # ---------------------------------------------------------- derivados
    @property
    def base_centavos(self):
        """Base do 1%: a venda menos o que a cláusula 4.5 exclui."""
        return max(0, self.valor_bruto_centavos - self.frete - self.imposto
                   - self.comissao_terceiro - self.servico_avulso)

    @property
    def fim_do_reembolso(self):
        """Último dia do prazo, contado da entrega (cláusula 4.2, c)."""
        if not self.data_entrega:
            return None
        return self.data_entrega + timedelta(days=PRAZO_REEMBOLSO_DIAS)

    def prazo_de_entrega(self):
        """Data-limite da entrega: 7 dias úteis contados do pagamento.

        Sábado e domingo não contam. Feriado não é considerado: não há
        calendário de feriados neste módulo, e um feriado esquecido aqui
        acusaria atraso que não houve. Quem quiser feriado passa o
        calendário, em vez de o código adivinhar.
        """
        if not self.data_pagamento:
            return None
        dia = self.data_pagamento
        uteis = 0
        while uteis < PRAZO_ENTREGA_DIAS_UTEIS:
            dia += timedelta(days=1)
            if dia.weekday() < 5:      # 0=segunda .. 4=sexta
                uteis += 1
        return dia

    def atraso_de_entrega(self, hoje=None):
        """None se não há o que medir; senão, os dias úteis de atraso.

        Devolve 0 enquanto está no prazo, e o número de dias úteis
        vencidos depois. Só faz sentido com status "pago" e sem entrega.
        """
        if self.status != "pago" or self.data_entrega:
            return None
        limite = self.prazo_de_entrega()
        if not limite:
            return None
        hoje = hoje or date.today()
        if hoje <= limite:
            return 0
        uteis = 0
        dia = limite
        while dia < hoje:
            dia += timedelta(days=1)
            if dia.weekday() < 5:
                uteis += 1
        return uteis

    def efetivada_em(self, hoje=None):
        """A venda já passou por pagamento + entrega + prazo de reembolso?

        Antes disso, nada é devido (cláusula 4.2). Enquanto a data não
        chega, o evento existe mas não conta.
        """
        if self.status != "pago":
            return False
        fim = self.fim_do_reembolso
        if not fim:
            return False
        return (hoje or date.today()) > fim

    @property
    def semana(self):
        """A semana de caixa da venda: a do pagamento."""
        return rotacao.chave_semana(self.data_pagamento) if self.data_pagamento else None

    def devido_centavos(self, hoje=None):
        """O 1%, em centavos, só se a venda já for efetiva."""
        if not self.efetivada_em(hoje):
            return 0
        return int(round(self.base_centavos * self.percentual))

    # ---------------------------------------------------------- formato
    def para_registro(self, hoje=None):
        """O dict que vai no banco e no arquivo de troca. Versionado."""
        return {
            "versao": VERSAO_EVENTO,
            # nomes do consumidor (Sistemas / Skip 88856)
            "codigo_afiliado": self.codigo_afiliado,
            "id_pedido": self.id_pedido,
            "valor_bruto": "%.2f" % (self.valor_bruto_centavos / 100.0),
            "moeda": self.moeda,
            "data_pagamento": (self.data_pagamento.isoformat()
                               if self.data_pagamento else None),
            "status": self.status,
            "data_entrega": (self.data_entrega.isoformat()
                             if self.data_entrega else None),
            # derivados (mesma conta dos dois lados, não cada um a sua)
            "valor_bruto_centavos": self.valor_bruto_centavos,
            "base_centavos": self.base_centavos,
            "semana": self.semana,
            "efetivada": self.efetivada_em(hoje),
            "fim_do_reembolso": (self.fim_do_reembolso.isoformat()
                                 if self.fim_do_reembolso else None),
            "prazo_de_entrega": (self.prazo_de_entrega().isoformat()
                                 if self.prazo_de_entrega() else None),
            "atraso_entrega_dias_uteis": self.atraso_de_entrega(hoje),
            "incidencia": {
                "frete_centavos": self.frete,
                "imposto_centavos": self.imposto,
                "comissao_terceiro_centavos": self.comissao_terceiro,
                "servico_avulso_centavos": self.servico_avulso,
            },
            "devido_centavos": self.devido_centavos(hoje),
            "origem": self.origem,
        }

    @classmethod
    def de_registro(cls, d, hoje=None):
        """Volta do dict. Recusa versão desconhecida em vez de adivinhar."""
        versao = str(d.get("versao", ""))
        if versao != VERSAO_EVENTO:
            raise ErroDeEvento("versao de evento nao suportada: %r" % versao)
        inc = d.get("incidencia") or {}
        return cls(
            codigo_afiliado=d.get("codigo_afiliado"),
            id_pedido=d.get("id_pedido"),
            valor_bruto=d.get("valor_bruto_centavos", 0) / 100.0,
            moeda=d.get("moeda", "BRL"),
            data_pagamento=d.get("data_pagamento"),
            status=d.get("status", "pendente"),
            data_entrega=d.get("data_entrega"),
            frete=(inc.get("frete_centavos") or 0) / 100.0,
            imposto=(inc.get("imposto_centavos") or 0) / 100.0,
            comissao_terceiro=(inc.get("comissao_terceiro_centavos") or 0) / 100.0,
            servico_avulso=(inc.get("servico_avulso_centavos") or 0) / 100.0,
            origem=d.get("origem", ""),
        )
