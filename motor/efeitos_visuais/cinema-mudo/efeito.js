/* Cinema mudo (Amanda, 2026-12-06; camada "tela"; base: a lógica de um efeito do Reel kit, reescrita aqui). O quadro
   vira um filme antigo: no corte a imagem fica em preto e branco envelhecido, com grão, poeira e a luz do projetor
   piscando, e uma íris preta fecha em volta da cabeça dela e anda com ela quadro a quadro (pelo rosto que o motor manda,
   params._rosto: o mesmo do vídeo, com o zoom de cada corte), sem nunca cobrir o rosto. No fim do quadro a íris fecha de
   vez no rosto e abre a cartela do cinema mudo: uma moldura dupla com cantos recortados se desenha, a frase dela entra
   palavra por palavra, um enfeite com um losango se abre e a palavra grande cai embaixo dele; a cartela balança no
   projetor. Um quadro antes do corte a íris abre de novo a partir do rosto dela, já em cores. A cartela cobre o rosto
   (exceção dela: curto e termina num corte). Sons: a íris fechando, o projetor rodando com a cartela e a palavra grande
   (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, a página toca na prévia).
   params: texto (a frase), destaque (a palavra grande, opcional), fonte (o motor manda _familia, _peso e _faixa), cartela
   (cor da cartela e da íris), letras (cor das letras, da moldura e do grão claro), _rosto ([[t, cx, cy, rx, ry]] em fração
   da tela). Só tweens na `tl`. Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var CARTELA = 1.8;      // s: a cartela ocupa o fim do quadro (a íris fechando, a cartela e a íris abrindo), até o corte
  var PARTE = 0.55;       // em quadro curto, a cartela fica com no máximo esta parte do quadro (tudo encolhe junto)
  var IRIS = 0.4;         // s: a íris fecha em volta da cabeça no começo do quadro
  var FOLGA = 1.32;       // o buraco da íris em relação ao rosto (1 = do tamanho do rosto): a cabeça inteira cabe nele
  var DESCE = 0.1;        // o centro do buraco desce isso do meio do rosto (em metades da altura do rosto)
  var BORDA = 6;          // px: o quanto a borda da íris é macia (como a lente de um filme antigo)
  var FECHA = 0.12;       // s: a íris fecha de vez no rosto, logo antes da cartela
  var ABRE = 0.24;        // s: a cartela abre em círculo do meio da tela
  var MOLDURA = 0.5;      // s: a moldura dupla se desenha a partir dos cantos
  var PALAVRAS = 0.42;    // s: o tempo em que as palavras da frase entram, uma a uma
  var SAI = 5;            // quadros: a íris que abre do rosto no fim, terminando um quadro antes do corte
  var CAIXA = [96, 380, 984, 1440];   // px: a moldura de fora (esquerda, topo, direita, base), dentro da área segura
  var CANTO = 34;         // px: o recorte dos cantos da moldura de dentro
  var LARGURA = 760;      // px: a largura máxima de cada linha
  var LETRA = 124;        // px: o tamanho da frase (diminui pra caber em até 3 linhas)
  var GRANDE = 1.6;       // a palavra grande em relação à frase (no máximo MAIOR px)
  var MAIOR = 200;
  var PESO = 500;         // o peso da letra quando a fonte tem vários (senão, o único que ela tem)
  var GRAO = 0.42;        // a força do grão do filme (0 = sem grão)
  var PISCA = [0.015, 0.09];   // o quanto a luz do projetor pisca (escurece de leve), a cada 2 quadros
  var BALANCO = [1.4, 2.2];    // px: o quanto a cartela balança no projetor (lado, altura), a cada 2 quadros
  var FILME = "grayscale(1) sepia(0.25) contrast(1.15) brightness(0.96)";   // o vídeo dela, como filme antigo
  var W = 1080, H = 1920, NS = "http://www.w3.org/2000/svg", QD = 1 / 30;

  function frase(p) { return String(p.texto || "").split(/\s+/).filter(Boolean); }
  function grande(p) { return String(p.destaque || "").trim(); }
  function hash(i) { var r = Math.sin(i * 12.9898 + 7.3) * 43758.5453; return r - Math.floor(r); }   // sempre igual (sem sorteio)

  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto e acaba antes do corte
  function tempos(p, inicio, duracao) {
    var fim = inicio + duracao, dc = Math.min(CARTELA, duracao * PARTE), k = dc / CARTELA, tc = fim - dc;
    var sai = Math.max(2, Math.round(SAI * Math.min(1, k * 1.5))), o0 = fim - QD - sai * QD;
    var tcard = tc + FECHA * k, n = frase(p).length, passo = n > 1 ? PALAVRAS * k / (n - 1) : 0, ps = [];
    for (var i = 0; i < n; i++) ps.push(tcard + 0.14 * k + i * passo);
    var tr = (n ? ps[n - 1] : tcard + 0.14 * k) + 0.1 * k;
    return {fim: fim, tc: tc, k: k, iris: Math.min(IRIS, Math.max(QD, (tc - inicio) * 0.6)), tcard: tcard,
            aberta: tcard + ABRE * k, palavras: ps, regra: tr, grande: tr + 0.14 * k, sai: sai, o0: o0};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["cinema-mudo"] = function (p, inicio, duracao) {
    var T = tempos(p, inicio, duracao), s = [[inicio, "iris.wav"], [T.tcard, "projetor.wav"]];   // o volume mora no catálogo
    if (grande(p)) s.push([T.grande, "destaque.wav"]);
    return s;
  };

  // a cabeça dela ao longo do quadro (params._rosto), em px da tela; sem rosto, um lugar de fábrica no alto do meio
  function rostos(p) {
    var r = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
    if (!r.length) r = [[0, 0.5, 0.33, 0.17, 0.13]];
    return r.map(function (x) { return {t: x[0], x: x[1] * W, y: (x[2] + x[4] * DESCE) * H, r: Math.max(x[3] * W, x[4] * H) * FOLGA}; });
  }
  function rostoEm(R, t) {
    if (t <= R[0].t) return R[0];
    for (var i = 1; i < R.length; i++) if (R[i].t >= t) {
      var a = R[i - 1], b = R[i], u = (t - a.t) / Math.max(1e-6, b.t - a.t);
      return {x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u, r: a.r + (b.r - a.r) * u};
    }
    return R[R.length - 1];
  }
  // a tela inteira menos um círculo (par-ímpar): a íris, vista por dentro do buraco
  function furo(cx, cy, r) {
    var c = "M0 0 H" + W + " V" + H + " H0 Z";
    if (r > 0.5) c += " M" + (cx - r).toFixed(1) + " " + cy.toFixed(1) + " a" + r.toFixed(1) + " " + r.toFixed(1) + " 0 1 0 " +
      (2 * r).toFixed(1) + " 0 a" + r.toFixed(1) + " " + r.toFixed(1) + " 0 1 0 " + (-2 * r).toFixed(1) + " 0 Z";
    return "path(evenodd, '" + c + "')";
  }
  function e3o(x) { return 1 - Math.pow(1 - x, 3); }
  function e2i(x) { return x * x; }
  function rgb(hx) { var v = /^#[0-9A-Fa-f]{6}$/.test(hx) ? hx : "#FFFFFF"; return [1, 3, 5].map(function (i) { return parseInt(v.substr(i, 2), 16) / 255; }); }

window.EFEITOS["cinema-mudo"] = function (el, p, inicio, duracao, tl) {
  var T = tempos(p, inicio, duracao), R = rostos(p), id = "cm" + Math.round(inicio * 1000);
  var cartela = /^#[0-9A-Fa-f]{6}$/.test(p.cartela || "") ? p.cartela : "#141414";
  var letras = /^#[0-9A-Fa-f]{6}$/.test(p.letras || "") ? p.letras : "#FFFFFF";
  var palavras = frase(p), txtG = grande(p), k = T.k;
  var fam = p._familia ? '"' + p._familia + '"' : "serif", faixa = String(p._faixa || "").split(" ").map(Number);
  var peso = faixa.length === 2 && faixa[1] > faixa[0] ? Math.max(faixa[0], Math.min(faixa[1], PESO)) : (p._peso || 400);
  var cv = document.createElement("canvas"), cx = cv.getContext("2d");
  function medir(t, px) { cx.font = peso + " " + px + "px " + fam; return cx.measureText(t).width || px * 0.5 * t.length; }
  if (document.fonts && document.fonts.load) document.fonts.load(peso + " 100px " + fam).catch(function () {});
  function no(tag, a, pai) { var n = document.createElementNS(NS, tag); for (var c in a) n.setAttribute(c, a[c]); if (pai) pai.appendChild(n); return n; }
  function div(css, pai) { var d = document.createElement("div"); d.style.cssText = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;" + css; (pai || raiz).appendChild(d); return d; }

  // o lugar pelo que o editor dá (camada "tela": a tela inteira em px), nunca pelo que o navegador mede
  var x0 = parseFloat(el.style.left) / 100 * W || 0, y0 = parseFloat(el.style.top) / 100 * H || 0;
  var raiz = document.createElement("div");
  raiz.style.cssText = "position:absolute;left:" + (-x0) + "px;top:" + (-y0) + "px;width:" + W + "px;height:" + H + "px;overflow:hidden;pointer-events:none";
  el.appendChild(raiz);

  // 1. o filme antigo por baixo de tudo: o vídeo dela em preto e branco envelhecido
  var filme = div("backdrop-filter:" + FILME + ";-webkit-backdrop-filter:" + FILME + ";opacity:0");
  // 2. a íris (a cor da cartela, bem escura), com a borda macia; o buraco anda com a cabeça dela
  var irisFora = div("filter:blur(" + BORDA + "px) brightness(0.3);opacity:0");
  var iris = div("background:" + cartela, irisFora);
  // 3. a cartela: abre em círculo do meio, balança no projetor
  var cardFora = div("opacity:0"), card = div("background:" + cartela, cardFora), balanca = div("", card);
  var svg = no("svg", {viewBox: "0 0 " + W + " " + H, width: W, height: H});
  svg.style.cssText = "position:absolute;left:0;top:0;overflow:visible";
  balanca.appendChild(svg);
  var X1 = CAIXA[0], Y1 = CAIXA[1], X2 = CAIXA[2], Y2 = CAIXA[3], a = X1 + 16, b = Y1 + 16, c = X2 - 16, d = Y2 - 16, r = CANTO;
  var traco = {fill: "none", stroke: letras, pathLength: 1, "stroke-dasharray": "1 1", "stroke-dashoffset": 1};
  var mold = [no("path", Object.assign({}, traco, {"stroke-width": 3,
      d: "M" + X1 + " " + Y1 + " H" + X2 + " V" + Y2 + " H" + X1 + " Z"}), svg),
    no("path", Object.assign({}, traco, {"stroke-width": 1.5,
      d: "M" + (a + r) + " " + b + " H" + (c - r) + " A" + r + " " + r + " 0 0 0 " + c + " " + (b + r) + " V" + (d - r) +
         " A" + r + " " + r + " 0 0 0 " + (c - r) + " " + d + " H" + (a + r) + " A" + r + " " + r + " 0 0 0 " + a + " " + (d - r) +
         " V" + (b + r) + " A" + r + " " + r + " 0 0 0 " + (a + r) + " " + b + " Z"}), svg)];
  function losango(x, y, s, pai) { return no("path", {d: "M" + x + " " + (y - s) + " l" + s + " " + s + " " + (-s) + " " + s + " " + (-s) + " " + (-s) + " Z", fill: letras, opacity: 0}, pai || svg); }
  var enfeites = [losango(a + 6, b + 6, 7), losango(c - 6, b + 6, 7), losango(a + 6, d - 6, 7), losango(c - 6, d - 6, 7),
                  losango(W / 2, Y1, 10), losango(W / 2, Y2, 10)];
  var texto = no("g", {"font-family": fam.replace(/"/g, "'"), "font-weight": peso, fill: letras}, svg);
  var els = palavras.map(function (w) { var t = no("text", {x: 0, y: 0, "font-size": 10, opacity: 0}, texto); t.textContent = w; return t; });
  var regra = no("g", {opacity: 0}, svg);
  var ramos = [no("path", Object.assign({}, traco, {"stroke-width": 1.5}), regra), no("path", Object.assign({}, traco, {"stroke-width": 1.5}), regra)];
  var miolo = no("path", {fill: letras}, regra);
  var elG = txtG ? no("text", {x: W / 2, y: 0, "font-size": 10, "text-anchor": "middle", opacity: 0}, texto) : null;
  if (elG) elG.textContent = txtG;
  // 4. a película por cima de tudo: o grão (claro e escuro), a poeira, o risco, a luz piscando e o escuro das bordas
  var pel = div("opacity:0");
  var gs = no("svg", {viewBox: "0 0 540 960", width: 540, height: 960});
  gs.style.cssText = "position:absolute;left:0;top:0;transform:scale(2);transform-origin:0 0;opacity:" + GRAO;
  var f = no("filter", {id: id + "g", x: 0, y: 0, width: 540, height: 960, filterUnits: "userSpaceOnUse"}, no("defs", {}, gs));
  var turb = no("feTurbulence", {type: "fractalNoise", baseFrequency: 0.78, numOctaves: 1, seed: 1, result: "n"}, f);
  var L = rgb(letras);
  no("feColorMatrix", {"in": "n", type: "matrix", result: "c",
    values: "0 0 0 0 " + L[0] + " 0 0 0 0 " + L[1] + " 0 0 0 0 " + L[2] + " 9 0 0 0 -5.7"}, f);
  no("feColorMatrix", {"in": "n", type: "matrix", result: "e", values: "0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -9 0 0 3.3"}, f);
  var fm = no("feMerge", {}, f); no("feMergeNode", {"in": "e"}, fm); no("feMergeNode", {"in": "c"}, fm);
  no("rect", {x: 0, y: 0, width: 540, height: 960, fill: "#000", filter: "url(#" + id + "g)"}, gs);
  var poeira = [0, 1, 2].map(function () { return no("circle", {cx: 0, cy: 0, r: 1, fill: letras, opacity: 0}, gs); });
  var risco = no("rect", {x: 0, y: 0, width: 0.8, height: 960, fill: letras, opacity: 0}, gs);
  pel.appendChild(gs);
  var pisca = div("background:" + cartela + ";filter:brightness(0);opacity:0", pel);
  div("background:radial-gradient(ellipse 75% 62% at 50% 46%, transparent 55%, " + cartela + " 100%);filter:brightness(0.4);opacity:0.75", pel);

  // as medidas da cartela, quando ela começa (com a fonte já carregada): a frase em até 3 linhas equilibradas, tão grande
  // quanto cabe na largura; o enfeite e a palavra grande embaixo; tudo no meio da moldura
  var M = null, fonteOk = function () { return !document.fonts || !document.fonts.check || document.fonts.check(peso + " 100px " + fam); };
  function linhas(fs) {
    var n = palavras.length, w = palavras.map(function (x) { return medir(x, fs); }), sp = medir(" ", fs), best = null;
    function larg(i, j) { var s = 0; for (var q = i; q < j; q++) s += w[q] + (q > i ? sp : 0); return s; }
    for (var nl = 1; nl <= Math.min(3, n) && !best; nl++) {
      var cortes = nl === 1 ? [[]] : [];
      if (nl === 2) for (var i = 1; i < n; i++) cortes.push([i]);
      if (nl === 3) for (var i2 = 1; i2 < n - 1; i2++) for (var j = i2 + 1; j < n; j++) cortes.push([i2, j]);
      cortes.forEach(function (cs) {
        var lim = [0].concat(cs, [n]), mx = 0;
        for (var q = 0; q < lim.length - 1; q++) mx = Math.max(mx, larg(lim[q], lim[q + 1]));
        if (mx <= LARGURA && (!best || mx < best.mx)) best = {mx: mx, lim: lim};
      });
    }
    return best && {lim: best.lim, w: w, sp: sp, larg: larg};
  }
  function m() {
    if (M && M.ok) return M;
    var fs = LETRA, lb = null;
    while (palavras.length && !(lb = linhas(fs)) && fs > 40) fs *= 0.93;
    if (palavras.length && !lb) lb = {lim: [0, palavras.length], w: palavras.map(function (x) { return medir(x, fs); }), sp: medir(" ", fs),
      larg: function () { return LARGURA; }};
    var nl = lb ? lb.lim.length - 1 : 0, lh = fs * 1.14;
    var fg = txtG ? Math.min(fs * GRANDE, MAIOR, LARGURA / Math.max(1, medir(txtG, 100)) * 100) : 0;
    var alto = nl * lh + (nl ? 34 : 0) + 22 + (fg ? 30 + fg * 0.92 : 0), top = (Y1 + Y2) / 2 - alto / 2 - 6;
    var pos = [];
    for (var q = 0; q < nl; q++) {
      var x = W / 2 - lb.larg(lb.lim[q], lb.lim[q + 1]) / 2, y = top + q * lh + fs * 0.86;
      for (var i = lb.lim[q]; i < lb.lim[q + 1]; i++) { pos.push([x, y]); x += lb.w[i] + lb.sp; }
    }
    var ry = top + nl * lh + (nl ? 34 : 0) + 11;
    M = {ok: fonteOk(), fs: fs, pos: pos, ry: ry, fg: fg, gy: ry + 11 + 30 + fg * 0.76};
    return M;
  }
  els.forEach(function (t, i) {
    tl.set(t, {attr: {x: function () { return m().pos[i][0].toFixed(1); }, y: function () { return m().pos[i][1].toFixed(1); },
      "font-size": function () { return m().fs.toFixed(1); }}}, T.tc);
  });
  if (elG) tl.set(elG, {attr: {y: function () { return m().gy.toFixed(1); }, "font-size": function () { return m().fg.toFixed(1); }}}, T.tc);
  tl.set(ramos[0], {attr: {d: function () { var y = m().ry; return "M" + (W / 2 - 18) + " " + y + " H" + (W / 2 - 150); }}}, T.tc);
  tl.set(ramos[1], {attr: {d: function () { var y = m().ry; return "M" + (W / 2 + 18) + " " + y + " H" + (W / 2 + 150); }}}, T.tc);
  tl.set(miolo, {attr: {d: function () { var y = m().ry; return "M" + W / 2 + " " + (y - 8) + " l8 8 -8 8 -8 -8 Z"; }}}, T.tc);

  // a linha do tempo (tudo volta ao começo se ela rebobinar)
  // o filme e a película entram no corte (1 quadro: antes apagados, depois acesos)
  tl.fromTo(filme, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, inicio);
  tl.fromTo(pel, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, inicio);
  tl.fromTo(irisFora, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, inicio);
  // a íris: fecha rápido em volta da cabeça, anda com ela, e perto do fim fecha de vez no rosto
  var R0 = Math.hypot(W, H);
  for (var q = 0; ; q++) {
    var t = inicio + q * QD;
    if (t > T.tcard + QD + 1e-4) break;
    var o = rostoEm(R, t), raio;
    if (t < inicio + T.iris) raio = R0 - (R0 - o.r) * e3o((t - inicio) / T.iris);
    else if (t < T.tc) raio = o.r;
    else raio = o.r * (1 - e2i(Math.min(1, (t - T.tc) / Math.max(QD, T.tcard - T.tc))));
    tl.set(iris, {clipPath: furo(o.x, o.y, raio)}, t);
  }
  // a cartela abre em círculo do meio; com ela aberta, a íris e o filme por baixo saem (a volta já é em cores)
  tl.fromTo(cardFora, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, T.tcard);
  tl.fromTo(card, {clipPath: "circle(0px at 540px 910px)"}, {clipPath: "circle(1300px at 540px 910px)", duration: ABRE * k,
    ease: "power2.inOut", immediateRender: false}, T.tcard);
  tl.set(irisFora, {opacity: 0}, T.aberta + QD);
  tl.set(filme, {opacity: 0}, T.aberta + QD);
  // a moldura se desenha dos cantos, os losangos acendem
  tl.fromTo(mold, {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: MOLDURA * k, ease: "power2.inOut",
    stagger: 0.06 * k, immediateRender: false}, T.tcard + 0.04 * k);
  tl.fromTo(enfeites, {opacity: 0}, {opacity: 1, duration: 0.1 * k, stagger: 0.03 * k, immediateRender: false}, T.tcard + 0.4 * k);
  // a frase, palavra por palavra (como letra de cartela: parada, só assenta de leve)
  els.forEach(function (t, i) {
    tl.fromTo(t, {opacity: 0, y: 10}, {opacity: 1, y: 0, duration: 0.14 * k, ease: "power2.out", immediateRender: false}, T.palavras[i]);
  });
  // o enfeite abre do losango pros lados, e a palavra grande cai embaixo dele
  tl.fromTo(regra, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, T.regra);
  tl.fromTo(ramos, {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: 0.22 * k, ease: "power3.out",
    immediateRender: false}, T.regra + QD);
  if (elG) tl.fromTo(elG, {opacity: 0, y: -16}, {opacity: 1, y: 0, duration: 0.2 * k, ease: "power3.out", immediateRender: false}, T.grande);

  // o projetor: o grão troca, a luz pisca, a poeira e o risco passam e a cartela balança, a cada 2 quadros
  for (var s = 0, ts = inicio; ts < T.o0 - 1e-4; ts += 2 * QD, s++) {
    tl.set(turb, {attr: {seed: s + 2}}, ts);
    tl.set(pisca, {opacity: PISCA[0] + (PISCA[1] - PISCA[0]) * hash(s + 11)}, ts);
    poeira.forEach(function (pc, j) {
      var v = hash(s * 3 + j + 40) > 0.55;
      tl.set(pc, {attr: {cx: (hash(s * 7 + j) * 540).toFixed(1), cy: (hash(s * 5 + j + 9) * 960).toFixed(1),
        r: (0.6 + 1.4 * hash(s + j * 13)).toFixed(2), opacity: v ? 0.5 : 0}}, ts);
    });
    tl.set(risco, {attr: {x: (60 + 420 * hash(Math.floor(s / 4) + 70)).toFixed(1), opacity: hash(s + 90) > 0.72 ? 0.35 : 0}}, ts);
    if (ts >= T.tcard - 1e-4) tl.set(balanca, {x: (hash(s + 31) - 0.5) * 2 * BALANCO[0], y: (hash(s + 57) - 0.5) * 2 * BALANCO[1]}, ts);
  }
  // a saída: um buraco abre do rosto dela, a película some junto, e um quadro antes do corte a tela é o vídeo dela
  if (T.aberta + 2 * QD < T.o0 - 1e-4) tl.set(card, {clipPath: furo(W / 2, 910, 0)}, T.aberta + 2 * QD);
  for (var j = 0; j < T.sai; j++) {
    var ts2 = T.o0 + j * QD, o2 = rostoEm(R, ts2), x = (j + 1) / T.sai;
    tl.set(card, {clipPath: furo(o2.x, o2.y, 30 + R0 * e2i(x))}, ts2);
  }
  tl.to(pel, {opacity: 0, duration: T.sai * QD, ease: "none"}, T.o0);
  tl.set(cardFora, {opacity: 0}, T.fim - QD);
};
})();
