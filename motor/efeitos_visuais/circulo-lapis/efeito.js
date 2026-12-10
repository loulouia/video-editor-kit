/* Círculo a lápis (Amanda, 2026-12-05; camada "tela"; base: a lógica de um efeito do Reel kit, reescrita aqui). Ela se
   aponta: a tela fica em preto e branco no corte, e um lápis na cor escolhida desenha uma volta torta em torno da
   cabeça dela (duas passadas, a segunda mais leve), escreve a palavra ao lado, à mão, e uma seta sai da palavra e cai
   na volta. Tudo segue a cabeça dela quadro a quadro, pelo rosto que o motor manda (params._rosto: o mesmo do vídeo,
   com o zoom de cada corte), então ela fica dentro da volta mesmo se mexendo.
   A palavra fica do lado com mais espaço e diminui pra caber na área segura; a volta passa em torno da cabeça, fora do
   rosto. Sons: o risco do lápis na volta e na palavra, e o risco curto da seta (nesta pasta; o motor põe no vídeo pelo
   EFEITOS_SONS, a página toca na prévia).
   params: texto (a palavra, "eu" de fábrica), fonte (o motor manda _familia e _peso; de fábrica a letra de mão), cor (do
   lápis), _rosto ([[t, cx, cy, rx, ry]] em fração da tela). Só tweens na `tl`. Contrato: motor/efeitos_visuais/CONTRATO.md.
   O que se ajusta mora aqui no topo: */
(function () {
  var PRETO_E_BRANCO = true;    // a tela fica em preto e branco no corte (o lápis continua colorido)
  var LACO = [1.45, 1.30];      // o tamanho da volta em relação ao rosto (largura, altura): passa em volta do cabelo
  var VOLTAS = 1.15;            // quantas voltas o lápis dá (passa um pouco do começo, como à mão)
  var TORTO = 0.05;             // o quanto a volta é torta (0 = elipse perfeita)
  var TRACO = [11, 5];          // px: a espessura da primeira e da segunda passada
  var PASSADA = 0.55;           // a força da segunda passada
  var LETRA = 130;              // px: o maior tamanho da palavra (diminui pra caber)
  var SETA = 9;                 // px: a espessura da seta
  var AFASTA = 120;             // px: a distância entre a ponta da seta (na volta) e o começo da palavra
  var CURVA = 70;               // px: o quanto a seta faz curva pra cima
  var TREME = 2.4;              // px: o quanto o traço treme (como à mão), a cada 3 quadros
  var SEGURO = [0.084, 0.12, 0.916, 0.892];   // a área segura do editor (config.AREA_SEGURA): a palavra nunca sai dela
  var TEMPOS = {volta: [0.12, 0.42], volta2: [0.20, 0.36], palavra: [0.72, 0.34], seta: [1.12, 0.16], ponta: [1.26, 0.07]};
                                // s: quando começa e quanto dura cada parte (em quadro curto tudo encolhe junto)
  var W = 1080, H = 1920, NS = "http://www.w3.org/2000/svg", QD = 1 / 30;

  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto e acaba antes do corte
  function tempos(inicio, duracao) {
    var fim = TEMPOS.ponta[0] + TEMPOS.ponta[1], k = Math.min(1, Math.max(duracao - QD, 0.1) / fim), o = {};
    for (var n in TEMPOS) o[n] = [inicio + TEMPOS[n][0] * k, TEMPOS[n][1] * k];
    return o;
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["circulo-lapis"] = function (p, inicio, duracao) {
    var T = tempos(inicio, duracao), s = [[T.volta[0], "risco.wav"], [T.seta[0], "sublinha.wav"]];
    if (String(p.texto || "").trim()) s.splice(1, 0, [T.palavra[0], "risco.wav"]);
    return s;
  };

  // a cabeça dela ao longo do quadro (params._rosto), em px da tela; sem rosto, um lugar de fábrica no meio
  function rostos(p) {
    var r = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
    if (!r.length) r = [[0, 0.5, 0.33, 0.15, 0.12]];
    return r.map(function (x) { return {t: x[0], x: x[1] * W, y: x[2] * H, rx: x[3] * W, ry: x[4] * H}; });
  }
  // a volta: começa no alto, do lado da palavra, e dá VOLTAS voltas, torta de leve (sempre igual: semente fixa)
  function volta(cx, cy, rx, ry, semente, lado) {
    var d = "", n = 52, a0 = -Math.PI / 2 + lado * 0.6;
    for (var i = 0; i <= n; i++) {
      var r = Math.sin((semente + i) * 12.9898) * 43758.5453; r -= Math.floor(r);
      var a = a0 - lado * (i / n) * Math.PI * 2 * VOLTAS, w = 1 + (r - 0.5) * TORTO + 0.05 * i / n;
      d += (i ? " L " : "M ") + (cx + rx * w * Math.cos(a)).toFixed(1) + " " + (cy + ry * w * Math.sin(a)).toFixed(1);
    }
    return d;
  }

window.EFEITOS["circulo-lapis"] = function (el, p, inicio, duracao, tl) {
  var R = rostos(p), c0 = R[0], T = tempos(inicio, duracao), id = "cl" + Math.round(inicio * 1000);
  var cor = /^#[0-9A-Fa-f]{6}$/.test(p.cor || "") ? p.cor : "#E8413C", txt = String(p.texto || "").trim();
  var fam = p._familia ? '"' + p._familia + '"' : "cursive", peso = p._peso || 400;
  var cv = document.createElement("canvas"), cx = cv.getContext("2d");
  function medir(t, px) { cx.font = peso + " " + px + "px " + fam; return cx.measureText(t).width || px * 0.55 * t.length; }
  if (document.fonts && document.fonts.load) document.fonts.load(peso + " 100px " + fam).catch(function () {});
  function no(tag, a, pai) { var n = document.createElementNS(NS, tag); for (var k in a) n.setAttribute(k, a[k]); if (pai) pai.appendChild(n); return n; }

  // o lugar pelo que o editor dá (camada "tela": a tela inteira em px), nunca pelo que o navegador mede
  var x0 = parseFloat(el.style.left) / 100 * W || 0, y0 = parseFloat(el.style.top) / 100 * H || 0;
  if (PRETO_E_BRANCO) {        // a tela em preto e branco, por baixo do lápis (a legenda fica por cima, como sempre)
    var pb = document.createElement("div");
    pb.style.cssText = "position:absolute;left:" + (-x0) + "px;top:" + (-y0) + "px;width:" + W + "px;height:" + H + "px;" +
      "backdrop-filter:grayscale(1);-webkit-backdrop-filter:grayscale(1);opacity:0";
    el.appendChild(pb);
    tl.fromTo(pb, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, inicio);
  }
  var svg = no("svg", {viewBox: "0 0 " + W + " " + H});
  svg.style.cssText = "position:absolute;left:" + (-x0) + "px;top:" + (-y0) + "px;width:" + W + "px;height:" + H + "px;overflow:visible";
  var defs = no("defs", {}, svg);
  var ft = no("filter", {id: id + "t", x: "-10%", y: "-10%", width: "120%", height: "120%"}, defs);   // o traço que treme
  var turb = no("feTurbulence", {type: "turbulence", baseFrequency: 0.04, numOctaves: 2, seed: 1, result: "t"}, ft);
  no("feDisplacementMap", {"in": "SourceGraphic", in2: "t", scale: TREME * 2, xChannelSelector: "R", yChannelSelector: "G"}, ft);
  var segue = no("g", {}, svg), lapis = no("g", {filter: "url(#" + id + "t)"}, segue);

  // o lado da palavra: o que tem mais espaço; a ponta da seta no canto de cima da volta, desse lado
  var lado = c0.x <= W / 2 ? 1 : -1, LX = c0.rx * LACO[0], LY = c0.ry * LACO[1];
  var traco = function (w, op) { return {fill: "none", stroke: cor, "stroke-width": w, "stroke-linecap": "round", "stroke-linejoin": "round",
    opacity: op, pathLength: 1, "stroke-dasharray": "1 1", "stroke-dashoffset": 1}; };
  var v1 = no("path", Object.assign(traco(TRACO[0], 1), {d: volta(c0.x, c0.y, LX, LY, 3, lado)}), lapis);
  var v2 = no("path", Object.assign(traco(TRACO[1], PASSADA), {d: volta(c0.x + 4, c0.y + 6, LX * 0.95, LY * 0.97, 41, lado)}), lapis);
  var px = c0.x + lado * LX * 0.72, py = c0.y - LY * 0.72;          // onde a seta cai na volta
  var palavra = txt ? no("text", {fill: cor, "font-family": fam.replace(/"/g, "'"), "font-weight": peso,
    "text-anchor": lado > 0 ? "start" : "end"}, lapis) : null;
  var cw = no("clipPath", {id: id + "w"}, defs), wipe = no("rect", {x: 0, y: 0, width: 0, height: H}, cw);
  if (palavra) { palavra.textContent = txt; palavra.setAttribute("clip-path", "url(#" + id + "w)"); }
  var seta = no("path", traco(SETA, 1), lapis), ponta = no("path", traco(SETA, 1), lapis);
  el.appendChild(svg);

  // as medidas da palavra e da seta, quando o lápis começa (com a fonte já carregada): a palavra ao lado da ponta, longe
  // da volta, e tão grande quanto cabe na área segura
  var M = null, fonteOk = function () { return !document.fonts || !document.fonts.check || document.fonts.check(peso + " 100px " + fam); };
  function m() {
    if (M && M.ok) return M;
    var bx = px + lado * AFASTA, by = py + 10;                      // o começo da palavra (o lado de perto da volta), ao lado da cabeça
    var room = lado > 0 ? SEGURO[2] * W - bx : bx - SEGURO[0] * W;
    var f = txt ? Math.max(48, Math.min(LETRA, room / Math.max(medir(txt, 100), 1) * 100 * 0.96, (by - SEGURO[1] * H) / 0.75)) : LETRA;
    var larg = txt ? medir(txt, f) : 0;
    if (txt) bx = lado > 0 ? Math.min(bx, SEGURO[2] * W - larg) : Math.max(bx, SEGURO[0] * W + larg);   // rosto grande: a palavra volta pra área segura
    var sx = bx - lado * 12, sy = by - f * 0.45;                    // a seta sai do meio do começo da palavra
    var cxq = (sx + px) / 2, cyq = Math.min(sy, py) - CURVA;
    var ang = Math.atan2(py - cyq, px - cxq), a1 = ang + 2.6, a2 = ang - 2.6, L = 34;
    M = {ok: fonteOk(), f: f, bx: bx, by: by, larg: larg,
         seta: "M " + sx.toFixed(1) + " " + sy.toFixed(1) + " Q " + cxq.toFixed(1) + " " + cyq.toFixed(1) + " " + px.toFixed(1) + " " + py.toFixed(1),
         ponta: "M " + (px + L * Math.cos(a1)).toFixed(1) + " " + (py + L * Math.sin(a1)).toFixed(1) + " L " + px.toFixed(1) + " " + py.toFixed(1) +
                " L " + (px + L * Math.cos(a2)).toFixed(1) + " " + (py + L * Math.sin(a2)).toFixed(1)};
    return M;
  }
  var comeca = T.volta[0];
  if (palavra) tl.set(palavra, {attr: {x: function () { return m().bx.toFixed(1); }, y: function () { return m().by.toFixed(1); },
    "font-size": function () { return m().f.toFixed(1); }}}, comeca);
  tl.set(seta, {attr: {d: function () { return m().seta; }}}, comeca);
  tl.set(ponta, {attr: {d: function () { return m().ponta; }}}, comeca);

  // o lápis: a volta (duas passadas), a palavra escrita da esquerda pra direita, a seta e a ponta dela
  // (cada traço fica escondido até o lápis chegar: sem o pontinho da ponta redonda antes; entra com 1 quadro)
  [[v1, T.volta, 1], [v2, T.volta2, PASSADA], [seta, T.seta, 1], [ponta, T.ponta, 1]].forEach(function (d) {
    d[0].style.opacity = 0;
    tl.fromTo(d[0], {opacity: 0}, {opacity: d[2], duration: QD, ease: "none", immediateRender: false}, d[1][0]);
    tl.fromTo(d[0], {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: d[1][1], ease: "power2.inOut", immediateRender: false}, d[1][0]);
  });
  if (palavra) tl.fromTo(wipe, {attr: {x: function () { var o = m(); return (lado > 0 ? o.bx : o.bx - o.larg) - 10; }, width: 0}},
    {attr: {width: function () { return m().larg + 30; }}, duration: T.palavra[1], ease: "none", immediateRender: false}, T.palavra[0]);

  // tudo segue a cabeça dela, quadro a quadro (o rosto que o motor manda), crescendo junto com o zoom
  R.forEach(function (r) {
    if (r.t < inicio - 1e-3 || r.t > inicio + duracao + 1e-3) return;
    var s = (r.rx / c0.rx + r.ry / c0.ry) / 2;
    tl.set(segue, {attr: {transform: "translate(" + r.x.toFixed(1) + " " + r.y.toFixed(1) + ") scale(" + s.toFixed(4) + ") translate(" +
      (-c0.x).toFixed(1) + " " + (-c0.y).toFixed(1) + ")"}}, r.t);
  });
  // o traço treme a cada 3 quadros, como desenho à mão, até o corte
  for (var t = inicio, k = 2; t < inicio + duracao; t += 3 * QD, k++) tl.set(turb, {attr: {seed: k}}, t);
};
})();
