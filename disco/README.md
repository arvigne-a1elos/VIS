# disco — a base reutilizável da A1ELOS

O que o site é: a *Enterprise*. O **disco** é a parte que pode ser acoplada
a qualquer projeto sem arrastar a numerologia junto.

## Regra única

**Nada aqui pode conhecer numerologia, produto ou preço.** Se um arquivo
do disco mencionar "energia", "caminho de vida" ou "mapa", ele pertence ao
motor de dobra, não ao disco.

## O que já voa sozinho (medido: copiado para pasta vazia, importou)

| Módulo | O que faz | Depende de |
|---|---|---|
| `disco.fontes` | 14 idiomas, RTL, CJK, registro de TTF | ReportLab |
| `disco.codigos` | código de resgate único, sqlite3 | nada além da stdlib |
| `disco.paleta` | cores e estilos de texto | ReportLab |
| `disco.tabela` | tabela de PDF que respeita o idioma | ReportLab |

As fontes DejaVu vão **dentro do pacote** (`disco/fonts/`): o Render não
tem DejaVu no sistema, e sem ela o árabe e o hebraico saem em branco.

## Como usar

```python
from disco import fontes, codigos, tabela, paleta

fontes.registrar_tudo()                  # uma vez, no início

regular, bold = fontes.fonte_para("ar")  # ('DejaVu', 'DejaVu-Bold')
t = tabela.tabela([["الاسم"], ["أنطونيو"]], lang="ar")

cofre = codigos.Cofre("codigos.db")
codigos_do_pedido = cofre.emitir([{"ref": "mapa-express", "qtd": 10}],
                                 pedido="PED-1")
cofre.resgatar(codigos_do_pedido[0]["codigo"], email="cliente@exemplo.com")
```

## As três armadilhas que este pacote existe para evitar

1. **`Table` ignora a fonte do `Paragraph`.** Ele usa Helvetica por padrão.
   Um PDF em árabe com os parágrafos certos e a tabela saindo "nnnnnnn".
   Use `disco.tabela`, que aplica `FONTNAME` explícito.

2. **`registerFont` não basta.** `Paragraph` exige `registerFontFamily`,
   senão estoura com `ps2tt`. `registrar_tudo()` faz os dois.

3. **Nunca dê `.upper()` num código de resgate.** O alfabeto é misto e
   difere maiúscula de minúscula; subir a caixa faz todo resgate cair em
   "não encontrado". `normalizar()` preserva a caixa de propósito.

## O que AINDA NÃO está no disco

- **O kit de PDF** (paginação, capa, sumário, caixa de texto, RTL de
  layout). Hoje vive entrelaçado no `pdf_service.py` do global-numerology,
  com 389 referências a numerologia contra 512 de infraestrutura.
- **O i18n do front** (`translations.js`, 14 idiomas, ~4.500 linhas).

Enquanto esses dois não saírem, o disco serve para *gerar documento
simples em qualquer idioma*, não para reproduzir um relatório completo.

## Versionamento

`0.1.0`. Mudou o contrato de uma função pública? Suba a versão e diga
o que quebrou. Quem copiou o disco não recebe aviso sozinho.
