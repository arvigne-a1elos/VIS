# VIS — decisões de arquitetura (08/12/2026)

Registro do que eu decidi ao construir, e por quê. Antonio pode mudar
qualquer uma; ficam aqui para não se perderem.

## 1. O VIS é GERADOR de ativos, não auto-poster

O estudo desenha publicação automática em Pinterest/Instagram/YouTube.
**Isso não é viável de graça**, e a razão é técnica, não preguiça:

| Canal | O que exige hoje |
|---|---|
| Pinterest | app aprovado + revisão da API |
| Instagram | conta Business + app Meta + revisão |
| YouTube | upload consome quota de 1.600 un/dia |

Cada um exige **conta de desenvolvedor aprovada** e revisão de política.
Um propulsor gratuito não pode depender disso: morreria no primeiro
cliente que não tem app aprovado.

**Portanto:** o VIS entrega o **pacote de publicação pronto** — imagem no
formato certo, título, descrição, CTA, link de destino e para onde vai.
O ato de postar é do humano (ou de um conector já autorizado). É a
diferença entre entregar a encomenda e dirigir o caminhão.

## 2. Página ponte = HTML estático, não Notion/Carrd

Notion e Carrd exigem conta e login em cada cliente. **GitHub Pages é
grátis, permanente e não pede cartão.** Então a ponte sai como HTML
autossuficiente, que a pessoa publica em qualquer lugar: Pages, Netlify,
seu próprio servidor, ou abre do próprio disco.

## 3. Criativo em Pillow local, não IA de imagem

DALL-E, Midjourney e afins são pagos por uso. Pillow é grátis para
sempre e roda offline. O criativo sai com **composição determinística**:
fundo, tipografia grande, benefício, CTA e selo. Menos plástico, mais
legível — que é o que converte em pin de oferta.

## 4. Métricas em CSV, não Google Analytics

Analytics exige OAuth, service account e configuração que nenhum
iniciante faz. CSV abre no Excel, no Sheets ou no LibreOffice e serve
para a única pergunta que importa na primeira semana: **qual criativo
trouxe clique**.

## 5. Tudo roda offline, sem chave de API

O propulsor não faz uma única chamada de rede. Isso significa:
- funciona no celular em modo avião
- não vaza dado de cliente
- não morre quando a API muda de preço ou de política
- não pede cartão de crédito em lugar nenhum

O único gasto possível é hospedar a ponte, e o GitHub Pages cobre isso.

## 6. O que fica para depois

- **Publicação assistida por conector**: quando Antonio já tiver uma
  conta aprovada, o mesmo pacote alimenta o conector. O formato de saída
  já está pronto para isso (ver `pacote.json`).
- **Vínculo com o global-numerology**: o VIS vira o "primeiro salto" —
  a pessoa cria a ponte, divulga, e o produto numerológico entra como
  oferta na ponte. Não é acoplamento de código, é de conteúdo.
