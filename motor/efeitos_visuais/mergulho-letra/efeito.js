/* Mergulho na letra (Amanda, 2026-12-02; camada "tela"). No fim do quadro, uma placa na cor escolhida cai do alto e
   bate na tela com a palavra vazada: ela aparece por dentro das letras, que abrem uma a uma num pulinho; a câmera
   mergulha no traço mais grosso de uma letra e cai no próximo corte, com o vídeo dela aberto. Pode cobrir o rosto
   (exceção dela: curto e termina num corte). Sons: a batida da placa, um tique por letra, o sopro do mergulho
   (batida.wav, tique.wav, mergulho.wav nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, a página toca na prévia;
   o volume de fábrica de cada um e os nomes que ela vê ficam no catálogo, e ela liga, desliga e muda o volume na fileira).
   params: texto (1 a 3 palavras, uma por linha, como ela escreveu), cor (da placa), fonte; o motor manda _familia e
   _peso (a fonte já carregada). Só tweens na `tl` (determinístico). As medidas da fonte são feitas na primeira vez que
   o efeito aparece (a fonte já carregou), nunca na montagem da página. O que se ajusta mora aqui no topo: */
(function () {
  var DUR = 1.8;          // s: o efeito ocupa só o fim do quadro, terminando no corte
  var QUEDA = 0.1;        // s: a placa cai do alto até bater
  var ABRIR = 0.6;        // s: as letras abrem, uma a uma (no máximo 35% do efeito)
  var MERGULHO = 0.55;    // s: o mergulho na letra (no máximo 33% do efeito)
  var PULO = [1.18, 1.06, 1];   // a letra abre um pouco maior e assenta, um tamanho por quadro
  var LARGURA = 0.86;     // da tela: a largura de cada linha
  var ALTURA = 0.66;      // da tela: o máximo de altura do bloco de linhas
  var ENGROSSA = 0.45;    // o mergulho só entra numa letra com o traço pelo menos isso do mais grosso da palavra
  var W = 1080, H = 1920, NS = "http://www.w3.org/2000/svg", QD = 1 / 30;

  function linhasDe(p) { return String(p.texto || "").split(/\s+/).filter(Boolean).slice(0, 3); }
  // os tempos do efeito: a mesma conta pro desenho e pros sons
  function tempos(p, inicio, duracao) {
    var n = Array.from(linhasDe(p).join("")).length, D = Math.min(duracao, DUR), fim = inicio + duracao, t0 = fim - D;
    var pousa = t0 + QUEDA, tMerg = Math.min(MERGULHO, D * 0.33), passo = Math.min(ABRIR, D * 0.35) / Math.max(1, n);
    var letras = [];
    for (var k = 0; k < n; k++) letras.push(pousa + 0.04 + k * passo);
    return {fim: fim, t0: t0, pousa: pousa, td: fim - tMerg, letras: letras};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["mergulho-letra"] = function (p, inicio, duracao) {
    if (!linhasDe(p).length) return [];
    var T = tempos(p, inicio, duracao), s = [[T.pousa, "batida.wav"]];      // o volume de cada som mora no catálogo
    T.letras.forEach(function (t) { s.push([t, "tique.wav"]); });
    s.push([T.td, "mergulho.wav"]);
    return s;
  };

window.EFEITOS["mergulho-letra"] = function (el, p, inicio, duracao, tl) {
  var linhas = linhasDe(p);
  if (!linhas.length) return;
  var T = tempos(p, inicio, duracao), antes = Math.max(0, inicio - 0.001);
  var fam = p._familia ? '"' + p._familia + '"' : (getComputedStyle(document.querySelector(".cap") || el).fontFamily || "sans-serif");
  var peso = p._peso || 800;
  var cv = document.createElement("canvas"), cx = cv.getContext("2d");
  function medir(t, px) { cx.font = peso + " " + px + "px " + fam; return cx.measureText(t).width || px * 0.6 * t.length; }
  // pede a fonte já na montagem: o vídeo só é fotografado depois de ela carregar, e as letras são medidas depois disso
  // (sem o pedido, a fonte só carregaria quando aparecesse, e a medida sairia com outra fonte)
  if (document.fonts && document.fonts.load) document.fonts.load(peso + " 100px " + fam).catch(function () {});

  // a placa: um retângulo com a palavra vazada (máscara: branco = placa, preto = buraco), uma letra por <text>
  var id = "mg" + Math.round(inicio * 1000);
  var fora = document.createElement("div"), dentro = document.createElement("div");
  fora.style.cssText = "position:absolute;inset:0;opacity:0;overflow:hidden";
  dentro.style.cssText = "position:absolute;inset:0;transform-origin:50% 50%";
  var svg = document.createElementNS(NS, "svg");
  function at(n, a) { for (var k in a) n.setAttribute(k, a[k]); return n; }
  at(svg, {viewBox: "0 0 " + W + " " + H, preserveAspectRatio: "none"});
  svg.style.cssText = "position:absolute;inset:0;width:100%;height:100%;overflow:visible";
  var mask = at(document.createElementNS(NS, "mask"), {id: id, maskUnits: "userSpaceOnUse", x: -2000, y: -2000, width: W + 4000, height: H + 4000});
  mask.appendChild(at(document.createElementNS(NS, "rect"), {x: -2000, y: -2000, width: W + 4000, height: H + 4000, fill: "white"}));
  var letras = [];
  linhas.forEach(function (l, i) {
    Array.from(l).forEach(function (c, k) {
      var t = at(document.createElementNS(NS, "text"), {"font-family": fam.replace(/"/g, "'"), "font-weight": peso, fill: "white", x: 0, y: 0, "font-size": 10});
      t.textContent = c;
      mask.appendChild(t);
      letras.push({el: t, c: c, linha: i, k: k});
    });
  });
  svg.appendChild(mask);
  svg.appendChild(at(document.createElementNS(NS, "rect"), {x: -2000, y: -2000, width: W + 4000, height: H + 4000,
    fill: p.cor || "#141414", mask: "url(#" + id + ")"}));
  dentro.appendChild(svg); fora.appendChild(dentro); el.appendChild(fora);

  // as medidas (uma vez, quando o efeito aparece): cada linha enche a largura, o bloco cabe na altura; onde mergulhar
  var M = null;
  function m() {
    if (M) return M;
    var fs = linhas.map(function (l) { return W * LARGURA / medir(l, 100) * 100; });
    var alt = fs.reduce(function (a, f) { return a + f * 0.86; }, 0);
    if (alt > H * ALTURA) fs = fs.map(function (f) { return f * H * ALTURA / alt; });
    alt = fs.reduce(function (a, f) { return a + f * 0.86; }, 0);
    var y = (H - alt) / 2, base = fs.map(function (f) { y += f * 0.86; return y - f * 0.12; });
    var L = letras.map(function (o) {
      var l = linhas[o.linha], f = fs[o.linha], x = W / 2 - medir(l, f) / 2 + medir(Array.from(l).slice(0, o.k).join(""), f), w = medir(o.c, f);
      return {x: x, y: base[o.linha], fs: f, cx: x + w / 2, cy: base[o.linha] - f * 0.36};
    });
    // onde mergulhar (Amanda, 2026-12-02: "o correto é dar o mergulho no centro do texto"): em cada letra, o ponto mais
    // "dentro" do traço (medido na própria letra, desenhada a 200 px); fica a letra mais perto do centro da tela entre as
    // de traço grosso o bastante (pelo menos ENGROSSA do traço mais grosso), pesando o zoom que cada uma pede
    var pts = [];
    letras.forEach(function (o, n) {
      if (!/\S/.test(o.c)) return;
      var px = 200, w = Math.ceil(medir(o.c, px)) + 20, h = Math.ceil(px * 1.2);
      cv.width = w; cv.height = h; cx.font = peso + " " + px + "px " + fam;
      cx.fillStyle = "#000"; cx.textBaseline = "alphabetic"; cx.fillText(o.c, 10, px);
      var a = cx.getImageData(0, 0, w, h).data, d = new Float32Array(w * h), i, xx, yy;
      for (i = 0; i < w * h; i++) d[i] = a[i * 4 + 3] > 128 ? 1e6 : 0;
      for (yy = 0; yy < h; yy++) for (xx = 0; xx < w; xx++) { i = yy * w + xx; if (!d[i]) continue;      // distância até a borda
        d[i] = Math.min(d[i], (xx ? d[i - 1] : 0) + 1, (yy ? d[i - w] : 0) + 1); }
      for (yy = h - 1; yy >= 0; yy--) for (xx = w - 1; xx >= 0; xx--) { i = yy * w + xx; if (!d[i]) continue;
        d[i] = Math.min(d[i], (xx < w - 1 ? d[i + 1] : 0) + 1, (yy < h - 1 ? d[i + w] : 0) + 1); }
      var j = 0; for (i = 1; i < w * h; i++) if (d[i] > d[j]) j = i;
      var esc = L[n].fs / px, g = d[j] * esc;
      if (g > 0) pts.push({x: L[n].x + (j % w - 10) * esc, y: L[n].y + (Math.floor(j / w) - px) * esc, g: g});
    });
    var gmax = pts.reduce(function (a, p) { return Math.max(a, p.g); }, 0), melhor = null;
    pts.forEach(function (p) {
      if (p.g < gmax * ENGROSSA) return;
      p.custo = (1 / p.g) * (1 + 2 * (Math.abs(p.x - W / 2) / (W / 2) + Math.abs(p.y - H / 2) / (H / 2)));
      if (!melhor || p.custo < melhor.custo) melhor = p;
    });
    melhor = melhor || {x: W / 2, y: H / 2, g: 20};
    M = {L: L, px: melhor.x, py: melhor.y, S: Math.min(600, 2400 / Math.max(4, melhor.g))};
    return M;
  }
  function pulo(n, s) { var o = m().L[n]; return "matrix(" + s + " 0 0 " + s + " " + (o.cx - s * o.cx).toFixed(2) + " " + (o.cy - s * o.cy).toFixed(2) + ")"; }
  // a janela do desenho no zoom z: o ponto do traço sai de onde está e chega ao centro da tela no fim do mergulho (v: 0 → 1)
  function janela(z, v) {
    var o = m(), sx = o.px + (W / 2 - o.px) * v, sy = o.py + (H / 2 - o.py) * v;
    return [o.px - sx / z, o.py - sy / z, W / z, H / z].map(function (x) { return x.toFixed(3); }).join(" ");
  }

  // a linha do tempo (tudo volta ao começo se ela rebobinar)
  tl.set(svg, {attr: {viewBox: "0 0 " + W + " " + H}}, antes);
  letras.forEach(function (o, n) {
    tl.set(o.el, {attr: {x: function () { return m().L[n].x.toFixed(2); }, y: function () { return m().L[n].y.toFixed(2); },
      "font-size": function () { return m().L[n].fs.toFixed(2); }, fill: "white", transform: "matrix(1 0 0 1 0 0)"}}, antes);
  });
  // a placa cai do alto, bate e quica de leve
  // a placa acende em 1 quadro (fromTo: antes dele, apagada; depois, acesa), nunca dois comandos no mesmo instante: no 1º
  // quadro do vídeo o "apaga" e o "acende" caíam no segundo 0 e, voltando a esse segundo, a placa não acendia mais (2026-12-03)
  tl.fromTo(fora, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, T.t0);
  tl.fromTo(dentro, {y: -H, scale: 1}, {y: 0, duration: QUEDA, ease: "power2.in", immediateRender: false}, T.t0);
  tl.to(dentro, {y: -22, duration: 0.06, ease: "power1.out"}, T.pousa);
  tl.to(dentro, {y: 0, duration: 0.07, ease: "power1.in"}, T.pousa + 0.06);
  tl.to(dentro, {scale: 1.04, duration: Math.max(0.05, T.td - T.pousa - 0.13), ease: "none"}, T.pousa + 0.13);
  // as letras abrem, uma a uma, um pouco maiores e assentando
  T.letras.forEach(function (t, n) {
    PULO.forEach(function (s, f) { tl.set(letras[n].el, {attr: {fill: "black", transform: function () { return pulo(n, s); }}}, t + f * QD); });
  });
  // o mergulho: a janela do desenho fecha em volta do ponto (a borda fica lisa a qualquer tamanho), crescendo por
  // multiplicação, devagar no começo e cada vez mais rápido, até a tela toda um quadro antes do corte
  var PASSOS = 12, tFim = Math.max(T.td + 0.1, T.fim - QD);
  for (var k = 1; k <= PASSOS; k++) {
    (function (k) {
      var a = T.td + (tFim - T.td) * Math.sqrt((k - 1) / PASSOS), b = T.td + (tFim - T.td) * Math.sqrt(k / PASSOS);
      tl.fromTo(svg, {attr: {viewBox: function () { return janela(Math.pow(m().S, (k - 1) / PASSOS), (k - 1) / PASSOS); }}},
        {attr: {viewBox: function () { return janela(Math.pow(m().S, k / PASSOS), k / PASSOS); }}, duration: b - a, ease: "none", immediateRender: false}, a);
    })(k);
  }
  tl.set(fora, {opacity: 0}, Math.max(T.td, T.fim - 0.001));
};
})();
