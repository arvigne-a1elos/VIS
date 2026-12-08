/* ===== BANNERS A1ELOS — versao estatica =====
   Adaptado do banners.js do global-numerology.

   DIFERENCA IMPORTANTE: o original busca /api/banner no servidor (Render).
   Os sites dos projetos estao no GitHub Pages, que e estatico e nao tem
   API. Aqui os banners vem de `banners.json`, no mesmo diretorio.

   Mesmo comportamento do original:
     - 3 zonas: topo, central, base
     - rotacao a cada 8s
     - imagem propria para celular
     - se o JSON falhar, o site continua funcionando (nunca derruba nada)

   Como usar na pagina:
     <div id="zonaTopo"></div>
     <div id="zonaCentral"></div>
     <div id="zonaBase"></div>
     <script src="banners.js"></script>
*/
(function () {
  var LISTA = [];

  var CSS = ".a1-zona{display:flex;gap:12px;justify-content:center;flex-wrap:wrap;"
    + "max-width:1000px;margin:26px auto;padding:0 16px}"
    + ".a1-banner{flex:1 1 340px;max-width:560px;min-height:90px;border-radius:10px;"
    + "overflow:hidden;background:#111;display:flex;align-items:center;justify-content:center;"
    + "border:1px solid #1f1f1f}"
    + ".a1-banner img{width:100%;height:auto;display:block;border-radius:10px}"
    + ".a1-banner:hover{border-color:rgba(201,169,78,.45)}";

  function injetarCSS() {
    var st = document.createElement("style");
    st.textContent = CSS;
    document.head.appendChild(st);
  }

  function ehCelular() {
    return (typeof window.orientation !== "undefined")
      || (navigator.userAgent.indexOf("Mobi") > -1);
  }

  function gruposPorPosicao() {
    var g = {};
    LISTA.forEach(function (b) {
      if (!b.ativo) return;
      (g[b.posicao] = g[b.posicao] || []).push(b);
    });
    return g;
  }

  function render() {
    var g = gruposPorPosicao();
    ["topo", "central", "base"].forEach(function (pos) {
      var zona = document.getElementById("zona" + pos.charAt(0).toUpperCase() + pos.slice(1));
      var itens = g[pos] || [];
      if (!zona || itens.length === 0) return;
      zona.className = "a1-zona";
      zona.innerHTML = "";
      itens.forEach(function (b, i) {
        var div = document.createElement("div");
        div.className = "a1-banner";
        div.dataset.pos = pos;
        div.dataset.idx = String(i);
        var src = (ehCelular() && b.imagem_url_mobile) ? b.imagem_url_mobile : b.imagem_url;
        div.innerHTML = '<a href="' + (b.url_anunciante || "#") + '" target="_blank" rel="noopener">'
          + '<img src="' + src + '" alt="' + (b.marca || "Banner") + '"></a>';
        zona.appendChild(div);
      });
    });
  }

  function rotacionar() {
    var g = gruposPorPosicao();
    var itensEl = document.querySelectorAll(".a1-banner");
    for (var k = 0; k < itensEl.length; k++) {
      var el = itensEl[k];
      var itens = g[el.dataset.pos] || [];
      if (itens.length < 2) continue;
      var img = el.querySelector("img");
      if (!img) continue;
      var idx = parseInt(el.dataset.idx, 10);
      var prox = (idx + 1) % itens.length;
      var b = itens[prox];
      el.dataset.idx = String(prox);
      img.setAttribute("src", (ehCelular() && b.imagem_url_mobile) ? b.imagem_url_mobile : b.imagem_url);
      var link = el.querySelector("a");
      if (link) link.setAttribute("href", b.url_anunciante || "#");
    }
  }

  function iniciar() {
    injetarCSS();
    // caminho relativo: funciona em qualquer subpasta do GitHub Pages
    var base = document.currentScript
      ? document.currentScript.src.replace(/banners\.js.*$/, "")
      : "";
    fetch(base + "banners.json")
      .then(function (r) { return r.json(); })
      .then(function (data) {
        LISTA = data || [];
        render();
        setInterval(rotacionar, 8000);
      })
      .catch(function () { /* banner fora do ar nunca derruba o site */ });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
