# VIS leve — integração em uma linha

O que é: o VIS dentro do seu site **sem** carregar o VIS no seu servidor.
Um arquivo de 27 KB que o visitante já sabe desenhar, e um JSON de 32 KB
com os textos nos 14 idiomas.

## Por que assim

| | VIS completo embutido | VIS leve |
|---|---|---|
| Pillow no servidor | sim | **não** |
| Fontes no servidor | 4,7 MB (JP + SC) | **0** |
| Arquivos novos no projeto | ~10 | **1** |
| Correção de texto | uma cópia por projeto | **uma só, vale para todos** |

O criativo é desenhado no navegador de quem visita. Ele já tem as fontes
do mundo instaladas — e quando não tem, o próprio VIS leve baixa a fonte
certa **só para quem precisa**, e só daquele idioma.

## Instalação

Duas linhas antes de `</body>`:

```html
<script>
  window.VIS = { produto: "Mapa Numerológico", link: "https://seu-site.com" };
</script>
<script src="https://arvigne-a1elos.github.io/VIS/vis-leve.js" defer></script>
```

Pronto. O painel aparece acima do `<footer>`.

Se o site usa o Global Numerology (paleta e filtros), use:

```html
<script src="https://global-numerology.onrender.com/api/vis/painel.js" defer></script>
```

## Opções

```js
window.VIS = {
  produto:  "Mapa Numerológico",  // nome no criativo (padrão: título da página)
  link:     "https://...",        // destino do criativo
  nicho:    "padroes",            // escolhe o arquétipo inicial
  lang:     "pt",                 // força idioma (padrão: lang da página)
  marca:    "A1ELOS",             // rodapé do criativo
  aderente: "abc123",             // código de rastreio do 1%
  base:     "",                   // onde estão os arquivos
  alvo:     "#vis-painel",        // onde inserir
  auto:     true                  // false = só registra window.VIS, sem desenhar
}
```

## O que o painel faz

- **Criativo** em três formatos (pin 1000×1500, quadrado 1080×1080, banner
  1200×628), com cinco gatilhos: oferta, prova, urgência, benefício,
  autoridade. Botão de baixar em PNG.
- **Textos por canal**: os 15 canais, cada texto já cortado no limite real
  daquele canal (passar do limite faz a rede cortar em silêncio).
- **Projeção de alcance**: quantos dias e quantas publicações para chegar
  a X cliques, com as premissas à vista e dois cenários.

## O que ele NÃO faz (de propósito)

- Não publica sozinho.
- Não chama API nenhuma com chave.
- Não manda dado do visitante para lugar nenhum. As únicas requisições são
  `vis-leve.json` e, quando o idioma exige, a fonte do idioma.

## Como mexer

```bash
# textos, canais, premissas ficam em Python
python -m vis_leve.dados > docs/vis-leve.json

# o cliente não precisa de build, mas dá para conferir a sintaxe
node --check docs/vis-leve.js
```

Os textos de cada idioma estão em `vis_leve/textos.py` (5 arquétipos × 14
idiomas) e os rótulos do painel em `vis_leve/ui.py`. O desenho do criativo
do servidor (opcional, precisa de Pillow) está em `vis_leve/png.py`.

## Para o dono do site que quer o PNG no servidor

```python
from fastapi import FastAPI
from vis_leve.api import registrar

app = FastAPI()
registrar(app, produto_padrao="Mapa Numerológico")
# GET /api/vis?lang=ja          -> o pacote
# GET /api/vis/criativo.png     -> o PNG (503 se não houver Pillow)
```

Sem `pip install pillow` a rota do PNG responde 503 e **nada mais quebra**:
o import é feito dentro da função, não no topo do módulo.

## Contrato

Uso gratuito. 1% sobre o valor da venda efetivada, só depois de pagamento
aprovado, produto entregue e prazo de reembolso encerrado. Ver
`CONTRATO-VIS.md`.
