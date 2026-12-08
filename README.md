# VIS — Venda por Imagem Seletiva

**Imagens que encontram quem já quer comprar.**

O VIS é um **propulsor de primeiro salto**: entrega, em minutos e sem
custo, tudo que uma pessoa precisa para começar a vender o produto de
outra pessoa como afiliado — o criativo, a página, o texto e o plano.

Não é plataforma. É o empurrão de largada.

## A regra que define o produto

> **Gratuito de verdade.** Nada de API paga, nada de cartão de crédito,
> nada de conta aprovada. Se a ferramenta cobrar, ela não entra.

Consequência prática e testada: o VIS **não faz nenhuma chamada de rede**.
Roda no celular em modo avião, não vaza dado de cliente e não morre quando
uma API muda de preço.

## O que ele gera

```
seu-projeto/
├── criativos/          5 PNGs — um por arquétipo de gatilho
├── pontes/index.html   página de destino autossuficiente
├── pacote.json         texto pronto para 3 canais, no limite de cada um
├── plano-30-dias.csv   o ciclo completo, com entrega por dia
└── LEIA-ME.md          o que fazer com cada arquivo
```

## Instalar e usar

```bash
# só precisa de Pillow
pip install pillow

python vis.py --nicho fitness \
              --produto "Curso de Treino em Casa" \
              --link "https://seu-link-de-afiliado" \
              --saida ./meu-vis
```

## Os três pilares

**1. Compra direcionada.** Fala com quem já demonstrou intenção
("comprar", "desconto", "oficial", "vale a pena"). Não tenta convencer
do zero — reduz o atrito.

**2. Lucro de terceiros.** O produto já existe, a página já converte, o
checkout já funciona. O VIS só conecta o tráfego qualificado ao que já
está pronto. Não se cria produto para começar.

**3. Gatilho visual.** Cinco arquétipos, cada um com paleta e promessa
próprias: **oferta, prova, urgência, benefício, autoridade**. Cinco
variações testáveis por produto, não uma aposta única.

## Por que não publica sozinho

Publicar automaticamente em Pinterest, Instagram e YouTube exige **app
de desenvolvedor aprovado** em cada rede, com revisão de política. Isso
não é gratuito nem imediato — e um propulsor que dependesse disso
quebraria na primeira pessoa sem app aprovado.

O VIS entrega o pacote pronto: imagem no formato certo, título no limite
do canal, descrição, CTA e horário sugerido. **O ato de postar é humano.**
A diferença é entregar a encomenda, não dirigir o caminhão.

## Estrutura

| Arquivo | Função |
|---|---|
| `vis.py` | a entrada: gera o pacote completo |
| `vis/criativo.py` | desenha o PNG com Pillow |
| `vis/ponte.py` | gera a página de destino em HTML |
| `vis/pacote.py` | texto no limite de cada canal |
| `vis/plano.py` | o ciclo de 30 dias calculado |
| `disco/` | base reutilizável da A1ELOS (fontes, códigos, tabela) |
| `docs/fontes-pesquisa/` | os estudos que originaram o método |

## Limites honestos

- **Idiomas**: o texto dos moldes está em português. O `disco` já
  suporta 14 idiomas; falta traduzir os molde de texto do VIS.
- **Criativo**: composição determinística, sem foto de produto. Para
  produto físico, a foto real converte mais.
- **Métricas**: o CSV registra; não coleta automático. Coleta exigiria
  API de cada canal.
- **Publicação**: manual, por decisão de arquitetura (ver acima).

## Origem

O método nasceu de uma conversa longa com IA, registrada em
`docs/fontes-pesquisa/`. O estudo tem a estrutura e as ideias; o código
aqui transforma em ferramenta que roda.

**Aviso que vale repetir**: prometer resultado que o produto não entrega
é o caminho mais rápido para a conta ser banida — e para o cliente
processar quem prometeu.
