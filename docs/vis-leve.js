/* ===== VIS LEVE — integração em uma linha =====
   Versão 1.0.0 · 08/12/2026 · A1ELOS

   POR QUE ELE EXISTE
   ------------------
   Embutir o VIS inteiro (Pillow + 4,7 MB de fontes CJK) dentro de cada
   site custa caro: peso no servidor, dependência nova e uma cópia do
   código para corrigir em cada projeto. Este arquivo resolve o mesmo
   problema pelo lado de lá: o site não gera nada, ele só MOSTRA. O
   criativo é desenhado pelo navegador do próprio visitante, que já tem
   as fontes de japonês, chinês, árabe e hebraico instaladas.

   Resultado: 1 arquivo, 0 dependência, 0 fonte no servidor, e a correção
   feita aqui vale para todos os sites ao mesmo tempo.

   COMO USAR
   ---------
     <script>
       window.VIS = { produto: "Mapa Numerológico", link: "https://..." };
     </script>
     <script src="https://arvigne-a1elos.github.io/VIS/vis-leve.js" defer></script>

   Opcional:
     window.VIS = {
       produto:  "Mapa Numerológico",   // nome que aparece no criativo
       link:     "https://...",         // destino do criativo
       nicho:    "padroes",             // escolhe o arquétipo inicial
       lang:     "pt",                  // força o idioma (senão usa o do navegador)
       marca:    "A1ELOS",              // rodapé do criativo
       aderente: "abc123",              // código de rastreio do 1%
       base:     "",                    // onde estão os arquivos (padrão: este script)
       alvo:     "#vis-painel",         // onde inserir (padrão: antes do rodapé)
       auto:     true                   // false = só registra window.VIS.painel
     }

   O painel aparece em UM lugar do site. Nada é enviado a servidor nenhum:
   nenhuma chamada de rede além de buscar vis-leve.json, que é um arquivo
   estático.
*/
(function () {
  "use strict";

  var VERSAO = "1.0.0";
  var CFG = (window.VIS && typeof window.VIS === "object") ? window.VIS : {};
  var SOBERANO = "https://arvigne-a1elos.github.io/VIS/";   /* o arquivo oficial */
  var DADOS = null;

  /* Onde estão os dados.
     document.currentScript NÃO é confiável: com defer, script injetado ou
     carregado depois do load, ele vem nulo. Já custou um painel em branco
     no teste. Então procuramos o próprio <script> na lista, e o último
     recurso é o endereço oficial do VIS. */
  function acharBase() {
    if (CFG.base) return CFG.base.replace(/\/?$/, "/");
    var cs = document.currentScript;
    if (cs && cs.src) return cs.src.replace(/vis-leve(\.min)?\.js.*$/, "");
    var lista = document.getElementsByTagName("script");
    for (var i = lista.length - 1; i >= 0; i--) {
      var s = lista[i].src || "";
      if (/vis-leve(\.min)?\.js(\?|#|$)/.test(s)) return s.replace(/vis-leve(\.min)?\.js.*$/, "");
      /* servido por uma rota de servidor (ex.: /api/vis/painel.js):
         os dados ficam em /static/, ao lado do cliente. */
      if (/painel\.js(\?|#|$)/.test(s)) return "/static/";
    }
    return SOBERANO;
  }

  var BASE = acharBase();

  /* ---------- utilidades ---------- */

  function el(tag, attrs, filhos) {
    var e = document.createElement(tag);
    if (attrs) for (var k in attrs) {
      if (k === "cls") e.className = attrs[k];
      else if (k === "txt") e.textContent = attrs[k];
      else if (k === "html") e.innerHTML = attrs[k];
      else e.setAttribute(k, attrs[k]);
    }
    (filhos || []).forEach(function (f) { if (f) e.appendChild(f); });
    return e;
  }

  /* Ordem de preferência: o que o site mandou, o idioma da PÁGINA, o
     idioma do navegador. O site manda porque o visitante pode estar
     lendo em japonês com o navegador em inglês — e o painel tem de falar
     a língua do texto em volta. */
  function idioma() {
    if (CFG.lang) return String(CFG.lang).toLowerCase().split("-")[0];
    /* o site pode guardar a escolha do visitante (o Global Numerology
       guarda em localStorage.lang) — essa é a voz mais alta, porque é
       o idioma em que a página em volta está escrita */
    var guardado = "";
    try { guardado = localStorage.getItem("lang") || ""; } catch (e) {}
    var dicas = [guardado, document.documentElement.lang, (navigator.language || ""), "pt"];
    for (var i = 0; i < dicas.length; i++) {
      var l = String(dicas[i] || "").toLowerCase().split("-")[0];
      if (l && DADOS && DADOS.ui && DADOS.ui[l]) return l;
    }
    return "pt";
  }

  function t(chave) {
    var l = idioma();
    var bloco = (DADOS.ui && (DADOS.ui[l] || DADOS.ui.pt)) || {};
    return bloco[chave] != null ? bloco[chave] : (DADOS.ui.pt[chave] || chave);
  }

  function textoDe(arquetipo, lang) {
    var todos = DADOS.textos || {};
    var bloco = todos[lang] || todos.pt;
    return bloco[arquetipo] || bloco.oferta;
  }

  /* ---------- qual arquétipo vale nesta semana (rotação) ----------
     Sem isto, a semana 2 entregava o MESMO arquivo da semana 1: o mapa
     arquetipo_por_nicho é estático e "padrao" caía sempre em "oferta".
     Cobrar por semana material que não muda é vender o mesmo produto
     duas vezes.

     A regra é a MESMA de vis_leve/rotacao.py — testes/teste_rotacao.py
     compara as duas numa bateria de datas. Se mudar uma, mude a outra:
       - semana começa na segunda (ISO 8601), como o prazo do contrato;
       - conta-se desde uma segunda fixa (2024-01-01), não pelo número
         ISO da semana, que volta a 1 em janeiro e quebraria a rotação;
       - o degrau é (semanas % 5) e o nicho define o ponto de partida. */
  var EPOCA_ROTACAO = Date.UTC(2024, 0, 1);   /* 2024-01-01, segunda-feira */
  var DIA = 86400000;

  function segundaDe(d) {
    var dow = (d.getUTCDay() + 6) % 7;        /* 0 = segunda */
    return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()) - dow * DIA;
  }

  function arquetipoDaSemana(recomendado, todos, d) {
    var lista = (todos && todos.length) ? todos
      : ["oferta", "prova", "urgencia", "beneficio", "autoridade"];
    var base = lista.indexOf(recomendado);
    if (base < 0) base = 0;
    var semanas = Math.round((segundaDe(d || new Date()) - EPOCA_ROTACAO) / (7 * DIA));
    var passo = ((semanas % lista.length) + lista.length) % lista.length;
    return lista[(base + passo) % lista.length];
  }

  function arquétipoInicial(d) {
    /* DADOS só existe depois do fetch: chamar isto antes derrubava o
       script inteiro no load e o painel nunca aparecia. */
    if (!DADOS) return "oferta";
    var nicho = String(CFG.nicho || "").toLowerCase().trim();
    var mapa = DADOS.arquetipo_por_nicho || {};
    return arquetipoDaSemana(mapa[nicho] || mapa.padrao || "oferta",
                             DADOS.arquetipos, d);
  }

  /* Corta no limite do canal sem cortar palavra no meio.
     É a MESMA regra do vis_leve/pacote.py — passar do limite faz o canal
     cortar o texto em silêncio. */
  function cortar(txt, limite) {
    if (txt.length <= limite) return txt;
    var corte = txt.slice(0, limite);
    if (corte.indexOf(" ") > -1) corte = corte.slice(0, corte.lastIndexOf(" "));
    return corte.replace(/[ ,.;]+$/, "") + "…";
  }

  function preencher(modelo, produto, nicho) {
    return String(modelo || "")
      .replace(/\{p\}/g, produto)
      .replace(/\{n\}/g, nicho || "");
  }

  /* ---------- o pacote do produto, idioma por idioma ---------- */

  function pacote(produto, lang, arquetipo) {
    var m = textoDe(arquetipo, lang);
    var canais = {};
    var limites = DADOS.limites || {};
    Object.keys(limites).forEach(function (canal) {
      var l = limites[canal];
      canais[canal] = {
        titulo: cortar(preencher(m.titulo, produto, CFG.nicho), l.titulo),
        descricao: cortar(preencher(m.descricao, produto, CFG.nicho), l.descricao),
        formato: l.formato,
        horario: l.melhor_horario
      };
    });
    return {
      produto: produto,
      arquetipo: arquetipo,
      cta: preencher(m.cta, produto, CFG.nicho),
      selo: preencher(m.selo, produto, CFG.nicho),
      titulo: preencher(m.titulo, produto, CFG.nicho),
      descricao: preencher(m.descricao, produto, CFG.nicho),
      canais: canais
    };
  }

  /* ---------- link com identificador de origem (cláusula 5.1) ---------- */

  function linkMarcado(link, codigo) {
    if (!link) return "";
    if (!codigo) return link;
    var base = link.split("?")[0];
    var consulta = link.indexOf("?") > -1 ? link.slice(link.indexOf("?") + 1) : "";
    var pares = consulta.split("&").filter(function (p) {
      return p && p.indexOf("vis=") !== 0;
    });
    pares.push("vis=" + encodeURIComponent(codigo));
    return base + "?" + pares.join("&");
  }

  /* ---------- o criativo, desenhado no navegador ---------- */

  var FORMATOS = {
    pin: [1000, 1500],
    quadrado: [1080, 1080],
    banner: [1200, 628]
  };

  /* Mesma paleta do vis/criativo.py: a cor carrega o gatilho. */
  var PALETAS = {
    oferta:     { fundo: "#0E1B2C", destaque: "#C9A94E" },
    prova:      { fundo: "#10321F", destaque: "#3FBF77" },
    urgencia:   { fundo: "#3A0E0E", destaque: "#E8543F" },
    beneficio:  { fundo: "#131A33", destaque: "#5B8DEF" },
    autoridade: { fundo: "#1A1A1A", destaque: "#C9A94E" },
    padrao:     { fundo: "#0E1B2C", destaque: "#C9A94E" }
  };

  /* ---------- fonte só quando falta ----------

     O plano é não carregar fonte nenhuma: o navegador do visitante tem.
     Mas isso depende da máquina dele, e não dá para supor. Em vez de
     acreditar, MEDIMOS: se o navegador não tem glifo para o japonês, todo
     caractere vira o mesmo quadradinho e a largura medida de duas frases
     japonesas diferentes sai igual.

     Quando isso acontece, aí sim baixamos a fonte certa — 2,6 MB que só
     quem precisa paga. Quem tem a fonte instalada não baixa nada.
  */
  var FONTES_CJK = {
    ja: { familia: "VIS Noto JP", url: "fonts/NotoSansJP-Bold.ttf" },
    zh: { familia: "VIS Noto SC", url: "fonts/NotoSansSC-Bold.ttf" }
  };
  var fontesTentadas = {};

  /* A sonda: um caractere SEM glifo em fonte nenhuma (U+FFFF) dá a largura
     do quadradinho substituto nesta máquina. Se um ideograma real mede
     exatamente isso, o navegador não o conhece e imprimiria tofu.

     A primeira versão desta função comparava duas frases japonesas — e
     deu errado: sem fonte CJK, as duas viram quadradinhos de largura
     fixa, mas a MEDIDA total ainda difere, porque o número de
     caracteres difere. Comparar total não serve: tem de ser por
     caractere, contra o quadradinho. */
  function medirToFu() {
    var ctx = document.createElement("canvas").getContext("2d");
    ctx.font = "bold 40px monospace";
    return ctx.measureText("\uFFFF").width;
  }

  function temGlifo(lang) {
    if (!FONTES_CJK[lang]) return true;              /* latino/RTL: outro caso */
    if (fontesTentadas[lang] === "ok") return true;
    var amostra = (lang === "ja") ? "\u65E5\u672C\u8A9E" : "\u4E2D\u6587\u5B57";
    var ctx = document.createElement("canvas").getContext("2d");
    ctx.font = "bold 40px monospace";
    var tofu = medirToFu();
    var larguras = [];
    for (var i = 0; i < amostra.length; i++) {
      larguras.push(ctx.measureText(amostra.charAt(i)).width);
    }
    /* todos iguais ao quadradinho = não tem glifo */
    var todosTofu = larguras.every(function (w) { return Math.abs(w - tofu) < 0.5; });
    return !todosTofu;
  }

  function garantirFonte(lang, aoPronto) {
    if (!FONTES_CJK[lang] || temGlifo(lang)) { aoPronto(); return; }
    if (fontesTentadas[lang] === "baixando") return;
    fontesTentadas[lang] = "baixando";
    var conf = FONTES_CJK[lang];
    try {
      var ondeFontes = CFG.fontes || BASE;   /* fonte pode vir de outro host */
      var f = new FontFace(conf.familia,
        "url(" + ondeFontes + conf.url + ")",
        { weight: "bold", style: "normal" });
      f.load().then(function (carregada) {
        document.fonts.add(carregada);
        fontesTentadas[lang] = "ok";
        aplicarFonteNoTexto(lang);
        aoPronto();
      }).catch(function () {
        fontesTentadas[lang] = "falhou";
        aoPronto();                                  /* mostra o que der */
      });
    } catch (e) {
      fontesTentadas[lang] = "falhou";
      aoPronto();
    }
  }

  /* Fontes: o navegador do visitante já tem. É por isso que este arquivo
     não carrega TTF nenhum — e é o que resolve japonês e chinês de graça. */
  /* Quando a fonte do idioma foi baixada, ela também precisa valer para o
     TEXTO do painel (botões, títulos, rótulos). O canvas não herda CSS:
     por isso aqui a fonte é aplicada nas duas frentes. Sem isso o
     criativo sai legível e os botões saem em quadradinhos. */
  function aplicarFonteNoTexto(lang) {
    if (fontesTentadas[lang] !== "ok" || !FONTES_CJK[lang]) return;
    var familia = "'" + FONTES_CJK[lang].familia + "', system-ui, -apple-system, sans-serif";
    document.documentElement.style.setProperty("--vl-fonte", familia);
  }

  function pilhaFontes(lang) {
    if (FONTES_CJK[lang] && fontesTentadas[lang] === "ok") {
      return "bold %dpx '" + FONTES_CJK[lang].familia + "', " +
             "sans-serif";
    }
    var extra = "";
    if (lang === "ja") extra = '"Hiragino Sans", "Yu Gothic", "Meiryo", ';
    else if (lang === "zh") extra = '"PingFang SC", "Microsoft YaHei", "SimHei", ';
    else if (lang === "ar") extra = '"Segoe UI", "Geeza Pro", "Noto Naskh Arabic", ';
    else if (lang === "he") extra = '"Segoe UI", "Arial Hebrew", "Noto Sans Hebrew", ';
    return "bold %dpx " + extra + 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
  }

  function quebrar(ctx, texto, larguraMax) {
    var palavras = String(texto || "").split(/\s+/).filter(Boolean);
    var linhas = [], atual = "";
    for (var i = 0; i < palavras.length; i++) {
      var teste = (atual + " " + palavras[i]).trim();
      if (ctx.measureText(teste).width <= larguraMax) atual = teste;
      else { if (atual) linhas.push(atual); atual = palavras[i]; }
    }
    if (atual) linhas.push(atual);
    return linhas.length ? linhas : [""];
  }

  function ajustar(ctx, texto, larguraMax, alturaMax, tamInicial, lang) {
    var tam = tamInicial;
    while (tam > 16) {
      ctx.font = pilhaFontes(lang).replace("%d", tam);
      var linhas = quebrar(ctx, texto, larguraMax);
      if (linhas.length * tam * 1.28 <= alturaMax) return { linhas: linhas, tam: tam };
      tam -= 4;
    }
    ctx.font = pilhaFontes(lang).replace("%d", 16);
    return { linhas: quebrar(ctx, texto, larguraMax), tam: 16 };
  }

  function desenhar(formato, dados, lang) {
    var dim = FORMATOS[formato] || FORMATOS.pin;
    var W = dim[0], H = dim[1];
    var p = PALETAS[dados.arquetipo] || PALETAS.padrao;
    var rtl = (lang === "ar" || lang === "he");

    var cv = document.createElement("canvas");
    cv.width = W; cv.height = H;
    var ctx = cv.getContext("2d");
    if (rtl) ctx.direction = "rtl";

    ctx.fillStyle = p.fundo;
    ctx.fillRect(0, 0, W, H);

    var margem = Math.round(W * 0.08);
    var util = W - margem * 2;

    ctx.fillStyle = p.destaque;
    ctx.fillRect(0, 0, W, Math.max(6, Math.round(H * 0.012)));

    var y = Math.round(H * 0.10);

    /* selo */
    if (dados.selo) {
      var tamSelo = Math.round(H * 0.032);
      ctx.font = pilhaFontes(lang).replace("%d", tamSelo);
      var lSelo = ctx.measureText(dados.selo).width;
      var ph = Math.round(H * 0.055);
      var x0 = rtl ? W - margem - (lSelo + 40) : margem;
      ctx.fillStyle = p.destaque;
      ctx.beginPath();
      var r = 8;
      ctx.moveTo(x0 + r, y);
      ctx.lineTo(x0 + lSelo + 40 - r, y);
      ctx.quadraticCurveTo(x0 + lSelo + 40, y, x0 + lSelo + 40, y + r);
      ctx.lineTo(x0 + lSelo + 40, y + ph - r);
      ctx.quadraticCurveTo(x0 + lSelo + 40, y + ph, x0 + lSelo + 40 - r, y + ph);
      ctx.lineTo(x0 + r, y + ph);
      ctx.quadraticCurveTo(x0, y + ph, x0, y + ph - r);
      ctx.lineTo(x0, y + r);
      ctx.quadraticCurveTo(x0, y, x0 + r, y);
      ctx.fill();
      ctx.fillStyle = p.fundo;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(dados.selo, x0 + (lSelo + 40) / 2, y + ph / 2);
      y += ph + Math.round(H * 0.05);
    }

    /* título */
    var t1 = ajustar(ctx, dados.titulo, util, Math.round(H * 0.34),
                     Math.round(H * 0.085), lang);
    ctx.font = pilhaFontes(lang).replace("%d", t1.tam);
    ctx.fillStyle = "#FFFFFF";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    for (var i = 0; i < t1.linhas.length; i++) {
      ctx.fillText(t1.linhas[i], W / 2, y);
      y += Math.round(t1.tam * 1.28);
    }

    /* subtítulo */
    if (dados.subtitulo) {
      y += Math.round(H * 0.03);
      var tamSub = Math.round(H * 0.028);
      ctx.font = pilhaFontes(lang).replace("%d", tamSub).replace("bold ", "");
      ctx.fillStyle = "#D8DDE3";
      var lSub = quebrar(ctx, dados.subtitulo, util);
      for (var j = 0; j < lSub.length && y < H * 0.75; j++) {
        ctx.fillText(lSub[j], W / 2, y);
        y += tamSub + 8;
      }
    }

    /* CTA */
    if (dados.cta) {
      var tamCta = Math.round(H * 0.034);
      ctx.font = pilhaFontes(lang).replace("%d", tamCta);
      var lCta = ctx.measureText(dados.cta).width;
      var bw = lCta + Math.round(W * 0.16);
      var bh = Math.round(H * 0.075);
      var bx = (W - bw) / 2, by = Math.round(H * 0.80);
      ctx.fillStyle = p.destaque;
      ctx.beginPath();
      var raio = bh / 2;
      ctx.moveTo(bx + raio, by);
      ctx.arcTo(bx + bw, by, bx + bw, by + bh, raio);
      ctx.arcTo(bx + bw, by + bh, bx, by + bh, raio);
      ctx.arcTo(bx, by + bh, bx, by, raio);
      ctx.arcTo(bx, by, bx + bw, by, raio);
      ctx.fill();
      ctx.fillStyle = p.fundo;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(dados.cta, W / 2, by + bh / 2);
    }

    /* rodapé */
    var tamPe = Math.round(H * 0.018);
    ctx.font = pilhaFontes(lang).replace("%d", tamPe).replace("bold ", "");
    ctx.fillStyle = "#8A94A0";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(dados.rodape || "", W / 2, H - Math.round(H * 0.035));

    return cv;
  }

  /* ---------- projeção de alcance (aritmética honesta) ---------- */

  function projetar(alvoCliques, canais, postsPorDia, ctr, conversao) {
    var porDia = 0;
    canais.forEach(function (c) { porDia += (DADOS.alcance[c] || 60) * postsPorDia; });
    if (porDia <= 0) return null;
    var cliquesDia = porDia * ctr;
    var dias = alvoCliques / cliquesDia;
    return {
      dias: Math.round(dias),
      publicacoes: Math.round(dias * canais.length * postsPorDia),
      vendas: Math.round(alvoCliques * conversao)
    };
  }

  /* ---------- montagem do painel ---------- */

  var CSS = ""
    + ".vl-wrap{max-width:940px;margin:38px auto;padding:0 20px;font-family:var(--vl-fonte,system-ui,-apple-system,'Segoe UI',Roboto,sans-serif)}"
    + ".vl-card{background:var(--vl-card,#111111);border:1px solid var(--vl-linha,#1f1f1f);border-radius:14px;padding:26px;color:var(--vl-texto,#e8e8e8)}"
    + ".vl-top{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:6px}"
    + ".vl-selo{font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--vl-ouro,#C9A94E);border:1px solid rgba(201,169,78,.4);border-radius:999px;padding:4px 10px}"
    + ".vl-card h3{margin:0;font-size:1.35rem;color:var(--vl-ouro,#C9A94E);font-weight:600}"
    + ".vl-sub{margin:6px 0 18px;color:var(--vl-cinza,#a0a0a0);font-size:.95rem;line-height:1.5}"
    + ".vl-tabs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px}"
    + ".vl-tab{background:transparent;border:1px solid var(--vl-linha,#2a2a2a);color:var(--vl-texto,#e8e8e8);border-radius:8px;padding:8px 14px;font-size:.86rem;cursor:pointer;font-family:inherit}"
    + ".vl-tab[aria-selected=true]{border-color:var(--vl-ouro,#C9A94E);color:var(--vl-ouro,#C9A94E);background:rgba(201,169,78,.08)}"
    + ".vl-painel[hidden]{display:none}"
    + ".vl-linha{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:10px 0}"
    + ".vl-btn{background:var(--vl-ouro,#C9A94E);color:#0a0a0a;border:0;border-radius:8px;padding:10px 16px;font-size:.88rem;font-weight:600;cursor:pointer;font-family:inherit}"
    + ".vl-btn.sec{background:transparent;color:var(--vl-texto,#e8e8e8);border:1px solid var(--vl-linha,#2a2a2a);font-weight:400}"
    + ".vl-btn:hover{filter:brightness(1.08)}"
    + ".vl-canal{border-top:1px solid var(--vl-linha,#1f1f1f);padding:12px 0}"
    + ".vl-canal:first-child{border-top:0}"
    + ".vl-canal h4{margin:0 0 4px;font-size:.9rem;color:var(--vl-ouro,#C9A94E);text-transform:capitalize;font-weight:600}"
    + ".vl-canal p{margin:0;font-size:.86rem;line-height:1.5;color:var(--vl-texto,#dcdcdc)}"
    + ".vl-meta{font-size:.75rem;color:var(--vl-cinza,#8a8a8a);margin-top:4px}"
    + ".vl-prev{display:flex;gap:12px;flex-wrap:wrap;margin-top:14px}"
    + ".vl-prev canvas{max-width:100%;height:auto;border-radius:10px;border:1px solid var(--vl-linha,#1f1f1f)}"
    + ".vl-nota{font-size:.75rem;color:var(--vl-cinza,#8a8a8a);margin-top:14px;line-height:1.5}"
    + ".vl-ok{color:#3FBF77;font-size:.75rem;margin-left:8px}"
    + ".vl-campo{background:#0a0a0a;color:var(--vl-texto,#e8e8e8);border:1px solid var(--vl-linha,#2a2a2a);border-radius:8px;padding:8px 12px;font-family:inherit;font-size:.86rem;width:110px}"
    + ".vl-obs{font-size:.75rem;color:var(--vl-cinza,#8a8a8a);margin:0 0 10px;line-height:1.5}"
    + ".vl-dever{background:rgba(201,169,78,.07);border-left:3px solid var(--vl-ouro,#C9A94E);"
    + "border-radius:6px;padding:10px 14px;margin:0 0 18px;font-size:.82rem;line-height:1.55}"
    + ".vl-dever strong{color:var(--vl-ouro,#C9A94E);display:block;margin-bottom:2px}"
    + ".vl-dever em{display:block;margin-top:4px;color:var(--vl-cinza,#a0a0a0);font-size:.78rem}"
    + ".vl-susp{border-color:rgba(232,84,63,.4)!important}"
    + ".vl-susp h3{color:#E8543F!important}"
    + ".vl-susp .vl-dever{border-left-color:#E8543F;background:rgba(232,84,63,.08)}"
    + ".vl-susp .vl-dever strong{color:#E8543F}";

  var estado = {
    aba: "criativo",
    produto: CFG.produto || "",
    arquetipo: null,          /* resolvido quando os dados chegam */
    canaisEscolhidos: ["pinterest", "instagram", "youtube", "whatsapp"]
  };

  function injetarCSS() {
    if (document.getElementById("vl-css")) return;
    var st = document.createElement("style");
    st.id = "vl-css";
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  function copiar(txt, aviso) {
    function feito() { if (aviso) { aviso.textContent = t("copiado"); setTimeout(function () { aviso.textContent = ""; }, 1800); } }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(feito, alternativa);
    } else alternativa();
    function alternativa() {
      var ta = document.createElement("textarea");
      ta.value = txt; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); feito(); } catch (e) {}
      document.body.removeChild(ta);
    }
  }

  var fontePendente = false;

  function abaCriativo(prod) {
    var lang = idioma();
    /* antes de desenhar em japonês/chinês, confirma que há glifo.
       Sem isso o criativo sai coberto de quadradinhos. */
    if (!temGlifo(lang) && fontesTentadas[lang] !== "falhou") {
      garantirFonte(lang, function () { rerender(); });
      if (fontesTentadas[lang] !== "ok") {
        return el("div", { cls: "vl-painel" }, [
          el("p", { cls: "vl-nota", txt: "Carregando a fonte do idioma…" })
        ]);
      }
    }
    /* fonte falhou (sem rede, arquivo ausente): desenhar assim mesmo.
       Melhor um criativo imperfeito do que um painel parado no aviso. */
    var diz = pacote(prod, lang, estado.arquetipo);
    var dados = {
      titulo: diz.titulo,
      subtitulo: diz.descricao.split(".")[0] + ".",
      cta: diz.cta,
      selo: diz.selo,
      arquetipo: estado.arquetipo,
      rodape: CFG.marca || ""
    };

    var linhaArq = el("div", { cls: "vl-linha" });
    (DADOS.arquetipos || []).forEach(function (a) {
      var b = el("button", {
        cls: "vl-btn sec", type: "button", txt: t("arq_" + a)
      });
      if (a === estado.arquetipo) { b.style.borderColor = "var(--vl-ouro,#C9A94E)"; b.style.color = "var(--vl-ouro,#C9A94E)"; }
      b.onclick = function () { estado.arquetipo = a; rerender(); };
      linhaArq.appendChild(b);
    });

    var prev = el("div", { cls: "vl-prev" });
    ["pin", "quadrado", "banner"].forEach(function (f) {
      var cv = desenhar(f, dados, idioma());
      var menor = f === "banner" ? 320 : 190;
      cv.style.width = menor + "px";
      cv.title = f;
      var baixar = el("a", {
        cls: "vl-btn sec",
        href: cv.toDataURL("image/png"),
        download: "vis-" + estado.arquetipo + "-" + f + ".png",
        txt: t("baixar") + " · " + f
      });
      var bloco = el("div", { style: "display:flex;flex-direction:column;gap:8px;align-items:flex-start" }, [cv, baixar]);
      prev.appendChild(bloco);
    });

    var aviso = el("span", { cls: "vl-ok" });
    var copiarTudo = el("button", { cls: "vl-btn", type: "button", txt: t("copiar") });
    copiarTudo.onclick = function () {
      copiar(diz.titulo + "\n\n" + diz.descricao + "\n\n" + diz.cta
             + (CFG.link ? "\n" + linkMarcado(CFG.link, CFG.aderente) : ""), aviso);
    };

    return el("div", { cls: "vl-painel" }, [
      linhaArq,
      el("div", { cls: "vl-linha" }, [copiarTudo, aviso]),
      prev,
      el("p", { cls: "vl-nota", txt: t("obs") })
    ]);
  }

  function abaCanais(prod) {
    var diz = pacote(prod, idioma(), estado.arquetipo);
    var caixa = el("div", { cls: "vl-painel" });
    Object.keys(diz.canais).forEach(function (canal) {
      var c = diz.canais[canal];
      var aviso = el("span", { cls: "vl-ok" });
      var b = el("button", { cls: "vl-btn sec", type: "button", txt: t("copiar") });
      b.onclick = function () {
        copiar(c.titulo + "\n\n" + c.descricao
               + (CFG.link ? "\n" + linkMarcado(CFG.link, CFG.aderente) : ""), aviso);
      };
      caixa.appendChild(el("div", { cls: "vl-canal" }, [
        el("h4", { txt: canal }),
        el("p", { txt: c.titulo }),
        el("p", { txt: c.descricao }),
        el("div", { cls: "vl-meta", txt: c.formato + " · " + c.horario }),
        el("div", { cls: "vl-linha" }, [b, aviso])
      ]));
    });
    return caixa;
  }

  /* ---------- declarar vendas (cláusulas 5.4 a 5.7) ----------
     A declaração é o preço do VIS gratuito. Aqui ela é feita em dez
     segundos, toda semana, inclusive para dizer zero — que é a certidão
     negativa e tem o mesmo valor de prazo da declaração com venda.

     Sem chave de aderente o envio não sai: declarar em nome de outro
     não pode ser anônimo. A chave é do cadastro, não do visitante. */
    /* Onde fica a API do VIS.
     Concatenar BASE + "../api/vis" e torcer deu errado no teste: o
     caminho com ".." chegou ao servidor sem ser normalizado. Aqui a URL é
     resolvida pelo próprio navegador, que sabe fazer isso. */
  function apiVis() {
    if (CFG.api) return String(CFG.api).replace(/\/?$/, "/");
    if (/^https?:/.test(BASE)) {
      var u = new URL(BASE);
      return u.origin + "/api/vis/";
    }
    return new URL("../api/vis/", new URL(BASE, location.href)).pathname;
  }

  function semanaAtual(d) {
    var t = d || new Date();
    var alvo = new Date(Date.UTC(t.getFullYear(), t.getMonth(), t.getDate()));
    var dia = alvo.getUTCDay() || 7;              /* domingo = 7 */
    alvo.setUTCDate(alvo.getUTCDate() + 4 - dia);
    var inicioAno = new Date(Date.UTC(alvo.getUTCFullYear(), 0, 1));
    var semana = Math.ceil(((alvo - inicioAno) / 86400000 + 1) / 7);
    return alvo.getUTCFullYear() + "-W" + (semana < 10 ? "0" : "") + semana;
  }

  function semanaPassada(chave) {
    var p = chave.split("-W"), ano = parseInt(p[0], 10), sem = parseInt(p[1], 10);
    if (sem > 1) return ano + "-W" + (sem - 1 < 10 ? "0" : "") + (sem - 1);
    /* última semana ISO do ano anterior: 28/dez está sempre nela */
    return semanaAtual(new Date(ano - 1, 11, 28));
  }

  function abaDeclarar() {
    var caixa = el("div", { cls: "vl-painel" });
    var confirmacao = estado._declOk
      ? el("p", { cls: "vl-ok", txt: t("decl_ok") + " (" + estado._declOk + ")" })
      : null;
    var chave = "";
    try { chave = localStorage.getItem("vis_chave") || CFG.chave || ""; } catch (e) {}

    var semanaSug = semanaPassada(semanaAtual());

    var campoSemana = el("input", { cls: "vl-campo", type: "text",
      value: semanaSug, style: "width:130px" });
    var campoValor = el("input", { cls: "vl-campo", type: "number",
      value: "", min: "0", step: "0.01", placeholder: "0,00" });
    var aviso = el("span", { cls: "vl-ok" });
    var erro = el("p", { cls: "vl-meta", style: "color:#E8543F" });
    var hist = el("div", { cls: "vl-canal" });

    var botao = el("button", { cls: "vl-btn", type: "button", txt: t("decl_enviar") });

    function mostrarHistorico(sit) {
      hist.innerHTML = "";
      var lista = (sit && sit.declaradas) || [];
      hist.appendChild(el("h4", { txt: t("decl_historico") }));
      if (!lista.length) {
        hist.appendChild(el("p", { cls: "vl-meta", txt: t("decl_vazio") }));
      } else {
        lista.forEach(function (w) {
          hist.appendChild(el("p", { cls: "vl-meta", txt: w }));
        });
      }
      if (sit && sit.prazo_proxima) {
        hist.appendChild(el("p", { cls: "vl-meta",
          txt: t("decl_prazo") + ": " + sit.prazo_proxima }));
      }
    }

    botao.onclick = function () {
      aviso.textContent = "";
      erro.textContent = "";
      if (!chave) { erro.textContent = t("decl_chave"); return; }
      var valor = parseFloat(String(campoValor.value).replace(",", ".")) || 0;
      var sem = (campoSemana.value || semanaSug).trim();
      botao.disabled = true;
      botao.textContent = "…";
      fetch(apiVis() + "declarar?aderente=" + encodeURIComponent(CFG.aderente || "") +
            "&valor=" + valor + "&semana=" + encodeURIComponent(sem) +
            "&chave=" + encodeURIComponent(chave), { method: "POST", mode: "cors" })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (j) {
          /* guarda a confirmação no estado ANTES de redesenhar: se ela
             ficasse só no DOM, o rerender() apagaria justo a mensagem
             que a pessoa precisa ver. */
          estado._declOk = sem;
          estado._situacao = j.situacao;
          campoValor.value = "";
          mostrarHistorico(j.situacao);
          if (j.situacao && j.situacao.suspenso === false) {
            aviso.textContent = t("decl_ok");
            setTimeout(function () { if (raiz) rerender(); }, 1400);
          } else {
            aviso.textContent = t("decl_ok");
          }
        })
        .catch(function () { erro.textContent = t("decl_erro"); })
        .then(function () { botao.disabled = false; botao.textContent = t("decl_enviar"); });
    };

    caixa.appendChild(el("div", { cls: "vl-linha" }, [
      el("span", { txt: t("decl_semana") }), campoSemana,
      el("span", { txt: t("decl_valor") }), campoValor
    ]));
    caixa.appendChild(el("div", { cls: "vl-linha" }, [botao, aviso]));
    caixa.appendChild(erro);
    caixa.appendChild(el("p", { cls: "vl-nota", txt: t("decl_zero") }));
    if (confirmacao) caixa.appendChild(confirmacao);
    caixa.appendChild(hist);

    /* busca a situação real, se houver aderente configurado */
    if (CFG.aderente) {
      fetch(apiVis() + "situacao?aderente=" + encodeURIComponent(CFG.aderente))
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (j) { if (j) mostrarHistorico(j); })
        .catch(function () { mostrarHistorico(null); });
    } else {
      mostrarHistorico(null);
    }
    return caixa;
  }

  function abaAlcance() {
    var campo = el("input", { cls: "vl-campo", type: "number", value: "1000", min: "10", step: "10" });
    var saida = el("p", { cls: "vl-meta" });
    function calc() {
      var alvo = parseInt(campo.value, 10) || 1000;
      var r = projetar(alvo, estado.canaisEscolhidos, 1,
                       DADOS.ctr[0], DADOS.conversao[0]);
      var otim = projetar(alvo, estado.canaisEscolhidos, 1,
                          DADOS.ctr[1], DADOS.conversao[1]);
      if (!r) return;
      saida.textContent = "";
      saida.appendChild(document.createTextNode(
        estado.canaisEscolhidos.length + " canais · " + alvo + " " + t("cliques") + ": "
        + r.dias + " dias e " + r.publicacoes + " publicações (conservador) · "
        + otim.dias + " dias e " + otim.publicacoes + " publicações (otimista)"));
    }
    campo.oninput = calc;
    var caixa = el("div", { cls: "vl-painel" }, [
      el("div", { cls: "vl-linha" }, [el("span", { txt: t("canais_q") }), campo]),
      saida,
      el("p", { cls: "vl-nota", txt: t("obs") })
    ]);
    estado._calc = calc;
    setTimeout(calc, 0);
    return caixa;
  }

  var raiz = null;

  function rerender() {
    if (!raiz) return;
    var corpo = raiz.querySelector(".vl-corpo");
    corpo.innerHTML = "";
    var prod = estado.produto || document.title || "o produto";
    if (estado.aba === "criativo") corpo.appendChild(abaCriativo(prod));
    else if (estado.aba === "canais") corpo.appendChild(abaCanais(prod));
    else if (estado.aba === "declarar") corpo.appendChild(abaDeclarar());
    else corpo.appendChild(abaAlcance());
    var abas = raiz.querySelectorAll(".vl-tab");
    for (var i = 0; i < abas.length; i++) {
      abas[i].setAttribute("aria-selected", abas[i].dataset.aba === estado.aba ? "true" : "false");
    }
  }

  /* ---------- suspensão ----------
     O cadastro do aderente pode estar suspenso (falta de declaração em
     duas semanas seguidas, ou decisão da A1ELOS). Nesse caso o painel NÃO
     gera nada — mostra o motivo e como regularizar. É a alavanca real do
     contrato: não se cobra, deixa-se de entregar. */
  function estaSuspenso() {
    if (CFG.suspenso === true) return true;
    if (CFG.suspenso && typeof CFG.suspenso === "object") return CFG.suspenso.ativo === true;
    return false;
  }

  function motivoSuspensao() {
    if (CFG.suspenso && typeof CFG.suspenso === "object" && CFG.suspenso.motivo) {
      return String(CFG.suspenso.motivo);
    }
    return "";
  }

  function montarSuspensao() {
    var caixa = el("div", { cls: "vl-wrap", dir: (idioma() === "ar" || idioma() === "he") ? "rtl" : "ltr" },
      [el("div", { cls: "vl-card vl-susp" }, [
        el("div", { cls: "vl-top" }, [el("span", { cls: "vl-selo", txt: t("susp_titulo") })]),
        el("h3", { txt: t("susp_titulo") }),
        el("p", { cls: "vl-sub", txt: t("susp_txt") }),
        motivoSuspensao() ? el("div", { cls: "vl-dever" }, [el("em", { txt: motivoSuspensao() })]) : null,
        el("p", { cls: "vl-nota", txt: t("semana_aviso") })
      ])]);
    var alvo = CFG.alvo ? document.querySelector(CFG.alvo) : null;
    if (alvo) alvo.appendChild(caixa);
    else {
      var pe = document.querySelector("footer");
      if (pe && pe.parentNode) pe.parentNode.insertBefore(caixa, pe);
      else document.body.appendChild(caixa);
    }
    return caixa;
  }

  function montarPainel() {
    injetarCSS();
    aplicarFonteNoTexto(idioma());
    if (estaSuspenso()) { montarSuspensao(); return; }
    var abas = el("div", { cls: "vl-tabs", role: "tablist" });
    [["criativo", t("gerar")], ["canais", t("canais")], ["alcance", t("alcance")],
     ["declarar", t("decl_titulo")]]
      .forEach(function (par) {
        var b = el("button", {
          cls: "vl-tab", type: "button", role: "tab", txt: par[1]
        });
        b.dataset.aba = par[0];
        b.onclick = function () { estado.aba = par[0]; rerender(); };
        abas.appendChild(b);
      });

    var corpo = el("div", { cls: "vl-corpo" });

    var topo = el("div", { cls: "vl-top" }, [
      el("span", { cls: "vl-selo", txt: t("gratuito") }),
      el("span", { cls: "vl-selo", txt: t("contrato") })
    ]);

    /* A CONSEQUÊNCIA, à vista e antes de usar.
       Quem usa o VIS recebe material de graça e, em troca, declara as
       vendas. Não declarar não é detalhe: em duas semanas o painel para
       sozinho. Esconder isso no contrato não é aviso, é pegadinha. */
    var avisoSemana = el("div", { cls: "vl-dever" }, [
      el("strong", { txt: t("semana_titulo") }),
      el("span", { txt: " " + t("semana_txt") }),
      el("em", { txt: " " + t("semana_aviso") })
    ]);

    var cartao = el("div", { cls: "vl-card" }, [
      topo,
      el("h3", { txt: t("painel_titulo") }),
      el("p", { cls: "vl-sub", txt: t("painel_sub") }),
      avisoSemana,
      abas,
      corpo
    ]);

    raiz = el("div", {
      cls: "vl-wrap",
      dir: (idioma() === "ar" || idioma() === "he") ? "rtl" : "ltr"
    }, [cartao]);

    var alvo = CFG.alvo ? document.querySelector(CFG.alvo) : null;
    if (alvo) {
      alvo.appendChild(raiz);
    } else {
      var pe = document.querySelector("footer");
      if (pe && pe.parentNode) pe.parentNode.insertBefore(raiz, pe);
      else document.body.appendChild(raiz);
    }
    rerender();
    vigiarIdioma();
  }

  /* O visitante troca de idioma no site e o painel tem de acompanhar.
     Não há evento confiável entre o site e este arquivo, então olhamos a
     preferência guardada — barato, e nunca redesenha à toa. */
  var ultimoIdioma = null;
  function vigiarIdioma() {
    if (ultimoIdioma === null) ultimoIdioma = idioma();
    setInterval(function () {
      var agora = idioma();
      if (agora === ultimoIdioma) return;
      ultimoIdioma = agora;
      if (raiz) raiz.setAttribute("dir", (agora === "ar" || agora === "he") ? "rtl" : "ltr");
      aplicarFonteNoTexto(agora);
      rerender();
    }, 1200);
  }

  /* ---------- carga dos dados ---------- */

  function carregar() {
    var url = (CFG.dados || (BASE + "vis-leve.json"));
    return fetch(url, { mode: "cors", credentials: "omit" })
      .then(function (r) {
        if (!r.ok) throw new Error("vis-leve.json: " + r.status);
        return r.json();
      })
      .then(function (j) { DADOS = j; return j; });
  }

  function iniciar() {
    if (!BASE && !CFG.dados) { console.warn("VIS: caminho dos dados nao encontrado. Use window.VIS.base."); return; }
    carregar().then(function () {
      if (!estado.arquetipo) estado.arquetipo = arquétipoInicial();
      window.VIS = window.VIS || {};
      window.VIS.versao = VERSAO;
      window.VIS.dados = function () { return DADOS; };
      window.VIS.pacote = function (produto, lang, arquetipo) {
        return pacote(produto || estado.produto, lang || idioma(), arquetipo || estado.arquetipo);
      };
      window.VIS.desenhar = function (formato, dados) { return desenhar(formato || "pin", dados, idioma()); };
      window.VIS.projetar = function (alvo, canais) {
        return projetar(alvo || 1000, canais || estado.canaisEscolhidos, 1, DADOS.ctr[0], DADOS.conversao[0]);
      };
      window.VIS.montar = montarPainel;
      if (CFG.auto !== false) {
        try { montarPainel(); }
        catch (e) { console.warn("VIS: painel nao montado", e); }
      }
    }).catch(function (e) {
      /* página que não carrega o VIS continua funcionando: nada quebra */
      console.warn("VIS leve indisponível:", e && e.message);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
