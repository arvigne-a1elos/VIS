# Como registrar o aceite do contrato

O contrato exige aceite expresso (cláusula 12). O VIS faz isso em duas
linhas, e **não há caminho para usar sem aceitar** — `registrar_aderente`
é a primeira chamada.

```python
from vis.rastreio import Rastreio

r = Rastreio("vis.db")
codigo = r.registrar_aderente("Nome Completo", "email@exemplo.com")
```

Isso grava: código do aderente, nome, e-mail, data/hora do aceite, versão
do contrato aceita e um hash de integridade do registro.

## O link rastreado

```python
link = r.marcar_link("https://hotmail.com/seu-produto?utm_source=pinterest", codigo)
# -> ...?utm_source=pinterest&vis=<codigo>
```

O parâmetro `vis=` é o que liga a venda ao aderente. Preserva os `utm_*`
que já existiam.

## Lançar venda

```python
r.lancar_venda(codigo, 497.00, pedido="PED-1")            # efetivada
r.lancar_venda(codigo, 297.00, pedido="PED-2", efetivada=False)  # ainda não
r.estornar("PED-2", codigo)                                # reembolsada
```

## Apurar

```python
r.apurar(codigo)
# {'vendas': 2, 'bruto': 794.0, 'percentual': 0.006,
#  'devido': 4.76, 'piso': 50.0, 'libera_repasse': False}
```

Só entra venda **efetivada e não estornada**. Venda pendente, cancelada ou
reembolsada não gera 0,60%.

## O que este módulo NÃO faz

Não consulta a plataforma de afiliado. Ele registra o que o aderente
informa; a conferência contra o painel da plataforma é humana. Ler a API
de vendas exigiria conta aprovada em cada plataforma — exatamente o que o
VIS promete não exigir.

## Arquivos

| Arquivo | Função |
|---|---|
| `CONTRATO-VIS.md` | o contrato completo, com anexo de pontos para advogado |
| `vis/rastreio.py` | aceite, link rastreado, lançamento e apuração |
