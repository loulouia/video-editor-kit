/* Impacto em tinta (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Um golpe
   numa palavra, no fim do quadro, até o corte: o quadro vira desenho de tinta em duas cores (o papel e a tinta), ela
   desenhada com traço fino no rosto e o corpo em massas de tinta, a sala some no papel. Pisca negativo, positivo,
   negativo, cada vez com linhas de foco novas que nascem do rosto dela e passam atrás dela; aí a palavra é carimbada e o
   desenho segura até o corte. A câmera leva o golpe (um empurrão no rosto e um tremor que assenta).
   Ela é o próprio quadro: a boca continua na fala. Tudo sai do recorte dela do quadro (classe "voce") passado por um filtro
   de tinta feito aqui; o vídeo dela ("original") fica por baixo, no resto do quadro.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original"), ela recortada ("voce"),
   p._rosto (o rosto, pro empurrão, as linhas e o queixo), p._cabeca (o topo da cabeça, pra palavra acima dela quando não
   cabe embaixo) e p._legenda (onde a legenda fica: a palavra nunca cai em cima dela). Sons: o golpe, o tique de cada
   virada e o carimbo (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro, então a prévia e o
   vídeo batem).
   params: texto (a palavra carimbada), fonte (o motor manda _familia e _peso), papel e tinta (as duas cores do desenho), sons.
   Só tweens na `tl`. Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var JANELA = 0.6;             // s: quanto o golpe dura, terminando no corte (quadro mais curto: o quadro inteiro, tudo encolhe junto)
  var PISCA = 6;                // quadros piscando (negativo, positivo, negativo, dois de cada) antes da palavra
  var CARIMBO = [1.30, 1.07];   // o tamanho da palavra no 1º e no 2º quadro depois de carimbada (depois, 1)
  var ROSTO_ALVO = 340;         // px: o empurrão aproxima até o rosto ter essa largura...
  var EMPURRA_MAX = 1.3;        // ...mas nunca mais que isso (1 = sem empurrão)
  var TREME = [26, 20, 16, 12, 14, 10];   // px: o tremor da câmera em cada quadro piscando
  var TREME_CARIMBO = [20, 11, 5, 2];     // px: o tremor quando a palavra bate
  var LETRA = [110, 280];       // px: o menor e o maior tamanho da palavra
  var LARGURA = 900;            // px: a palavra cabe nessa largura (a área segura)
  var CONTORNO = 0.06;          // a borda de tinta da palavra, em fração do tamanho da letra (lê em qualquer roupa)
  var SOMBRA = 0.045;           // a sombra dura da palavra, em fração do tamanho da letra
  var FOLGA = 34;               // px entre a palavra e o queixo, a legenda ou o topo da cabeça
  var SEGURO = [0.12, 0.892];   // fração da tela: a área segura do Instagram em cima e embaixo
  var TRACO_FINO = [1.3, 3.0];  // px: o desfoque do traço fino do rosto (o fino e o largo; a linha sai onde o fino é mais escuro)
  var ESCURO_ROSTO = 0.17;      // abaixo dessa luz, a cabeça vira tinta cheia (o cabelo, a sobrancelha)
  var TRACO_CORPO = [4, 7];     // px: o mesmo do traço, mais largo, pro corpo (só as formas grandes)
  var ESCURO_CORPO = 0.45;      // abaixo dessa luz, o corpo vira tinta cheia (a roupa)
  var CORPO = 0.15;             // alturas de rosto abaixo do queixo: onde o corpo começa
  var FATOR = [0.97, 0.92];     // a linha sai onde o traço fino fica mais escuro que isso do largo, na cabeça e no corpo (menos = menos linhas)
  var DURO = [2, 0.6];          // a beirada do recorte vira seca (px de alisado e o corte): nada de cinza onde ele é meio transparente
  var BORDA = 3;                // px: o contorno de tinta por dentro da silhueta dela
  var LINHAS = {densidade: 1, segura: 0.75, curtas: 150, ponta: [1.06, 1.75]};
                                // as linhas de foco: a densidade piscando e segurando, as curtas da borda, onde a ponta para (em rostos)
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  function rnd(i, s) { var x = Math.sin(i * 12.9898 + s * 78.233) * 43758.5453; return x - Math.floor(x); }   // fixo: sai igual toda vez

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro); o golpe termina no corte
  function tempos(duracao) {
    var n = Math.max(2, Math.floor((duracao - 0.001) / QD)), j = Math.min(n, Math.round(JANELA / QD));
    var k = j / Math.round(JANELA / QD), pisca = Math.max(1, Math.min(j - 1, Math.round(PISCA * k)));
    return {t0: (n - j) * QD, n: j, pisca: pisca, vira: Math.max(1, Math.round(pisca / 3))};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["impacto-tinta"] = function (p, inicio, duracao) {
    var T = tempos(duracao), a = inicio + T.t0, s = [[a, "golpe.wav"]];
    for (var f = T.vira; f < T.pisca; f += T.vira) s.push([a + f * QD, "virada.wav"]);
    if (String(p.texto || "").trim()) s.push([a + T.pisca * QD, "carimbo.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function rgb(c) { return [1, 3, 5].map(function (i) { return (parseInt(c.substr(i, 2), 16) / 255).toFixed(4); }); }

  // as linhas de foco de uma vez: riscadas como numa página de mangá, grossas fora da tela e afinando até uma ponta que
  // para antes do rosto, em rajadas irregulares, mais uma passada de riscos curtos na borda
  function linhas(seed, cx, cy, rx, ry, dens, fino) {
    var far = 1.15 * Math.hypot(Math.max(cx, W - cx), Math.max(cy, H - cy)), d = "", i = 0;
    function risco(th, r0, wd) {
      var c = Math.cos(th), s = Math.sin(th), b = Math.hypot(rx * c, ry * s) * r0, nx = -s * wd / 2, ny = c * wd / 2;
      d += "M" + (cx + c * b).toFixed(1) + " " + (cy + s * b).toFixed(1) + "L" + (cx + c * far + nx).toFixed(1) + " " + (cy + s * far + ny).toFixed(1) +
           "L" + (cx + c * far - nx).toFixed(1) + " " + (cy + s * far - ny).toFixed(1) + "Z";
    }
    var th = rnd(i++, seed) * Math.PI * 2, fim = th + Math.PI * 2;
    while (th < fim) {
      for (var m = 2 + Math.floor(rnd(i++, seed) * 5); m > 0; m--) {
        var q = rnd(i++, seed), u = rnd(i++, seed);
        var wd = q < 0.62 ? 1.6 + u * 3.4 : q < 0.92 ? 6 + u * 9 : 18 + u * 22;
        risco(th, LINHAS.ponta[0] + rnd(i++, seed) * (LINHAS.ponta[1] - LINHAS.ponta[0]), wd * fino);
        th += (0.006 + rnd(i++, seed) * 0.016) / dens;
      }
      th += (0.03 + rnd(i++, seed) * 0.07) / dens;
    }
    for (var k = 0; k < LINHAS.curtas * dens; k++) risco(rnd(i++, seed) * Math.PI * 2, 2.4 + rnd(i++, seed) * 1.2, (2 + rnd(i++, seed) * 7) * fino);
    return d;
  }

window.EFEITOS["impacto-tinta"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  orig.style.cssText = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;";
  if (sala) sala.style.opacity = 0;
  if (!voce) return;
  var T = tempos(duracao), at = function (f) { return inicio + T.t0 + f * QD; }, id = "it" + Math.round(inicio * 1000);
  var papel = hex(p.papel, "#FFFFFF"), tinta = hex(p.tinta, "#141414"), P = rgb(papel), I = rgb(tinta);
  var txt = String(p.texto || "").trim().toUpperCase();
  var fam = '"' + (p._familia || "sans-serif") + '", sans-serif', peso = p._peso || 800;

  // o rosto dela em cada quadro do golpe (px da tela); sem rosto, um lugar de fábrica no meio
  var R = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  if (!R.length) R = [[0, 0.5, 0.36, 0.12, 0.09]];
  function rosto(t) { t += inicio; var r = R[0]; for (var n = 0; n < R.length && R[n][0] <= t + 1e-3; n++) r = R[n];
    return {x: r[1] * W, y: r[2] * H, rx: r[3] * W, ry: r[4] * H}; }
  var r0 = rosto(T.t0);

  // o empurrão no rosto (escala em volta dele, sem nunca mostrar a borda) e o tremor de cada quadro
  var S0 = Math.max(1, Math.min(EMPURRA_MAX, ROSTO_ALVO / (2 * r0.rx)));
  function camera(f) {
    var r = rosto(T.t0 + f * QD), amp = Math.max(TREME[f] || 0, TREME_CARIMBO[f - T.pisca] || 0) * (T.n / Math.round(JANELA / QD));
    var s = S0 * Math.max(1 + 0.07 * Math.pow(0.72, f), 1 + amp / 470);
    var tx = r0.x * (1 - s) + (rnd(f, 7) * 2 - 1) * amp, ty = r0.y * (1 - s) + (rnd(f, 11) * 2 - 1) * amp;
    return {s: s, x: Math.min(0, Math.max(W - W * s, tx)), y: Math.min(0, Math.max(H - H * s, ty)), r: r};
  }

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); pai.appendChild(e); return e; }

  // os filtros: a tinta (ela em preto e branco: traço fino na cabeça, massas no corpo, contorno por dentro) e as duas cores
  var defs = no(no(el, "svg", {width: 0, height: 0, style: "position:absolute"}), "defs", {});
  var fi = no(defs, "filter", {id: id + "i", x: 0, y: 0, width: W, height: H, filterUnits: "userSpaceOnUse", primitiveUnits: "userSpaceOnUse",
                               "color-interpolation-filters": "sRGB"});
  no(fi, "feFlood", {"flood-color": "#fff", result: "branco"});
  no(fi, "feComposite", {"in": "SourceGraphic", in2: "branco", operator: "over", result: "chapado"});
  no(fi, "feColorMatrix", {"in": "chapado", type: "matrix", values: ".40 .45 .15 0 0 .40 .45 .15 0 0 .40 .45 .15 0 0 0 0 0 1 0", result: "g"});
  // branco onde não há linha nem tinta cheia: (fino - largo*fator + folga > 0) e (largo > escuro). A conta soma
  // fator pra a transparência ficar inteira (a conta mexe nela também) e corta em fator - folga
  function traco(b, escuro, fator, folga, nome) {
    no(fi, "feGaussianBlur", {"in": "g", stdDeviation: b[0], result: nome + "a"});
    no(fi, "feGaussianBlur", {"in": "g", stdDeviation: b[1], result: nome + "b"});
    no(fi, "feComposite", {"in": nome + "a", in2: nome + "b", operator: "arithmetic", k1: 0, k2: 1, k3: -fator, k4: fator, result: nome + "c"});
    var l = no(fi, "feComponentTransfer", {"in": nome + "c", result: nome + "l"});
    ["R", "G", "B"].forEach(function (c) { no(l, "feFunc" + c, {type: "linear", slope: 60, intercept: (-60 * (fator - folga)).toFixed(3)}); });
    var e = no(fi, "feComponentTransfer", {"in": nome + "b", result: nome + "e"});
    ["R", "G", "B"].forEach(function (c) { no(e, "feFunc" + c, {type: "linear", slope: 40, intercept: (-40 * escuro).toFixed(2)}); });
    no(fi, "feComposite", {"in": nome + "l", in2: nome + "e", operator: "arithmetic", k1: 1, k2: 0, k3: 0, k4: 0, result: nome});
  }
  traco(TRACO_FINO, ESCURO_ROSTO, FATOR[0], 0.012, "cab");
  traco(TRACO_CORPO, ESCURO_CORPO, FATOR[1], 0.01, "cor");
  // o corpo começa um pouco abaixo do queixo (anda com ela): em cima o traço fino, embaixo as massas, com emenda macia
  var corte = no(fi, "feFlood", {"flood-color": "#fff", x: -50, y: (r0.y + r0.ry * (1 + 2 * CORPO)).toFixed(0), width: W + 100, height: H, result: "m0"});
  no(fi, "feGaussianBlur", {"in": "m0", stdDeviation: 16, result: "m"});
  no(fi, "feComposite", {"in": "cab", in2: "m", operator: "out", result: "cab2"});
  no(fi, "feComposite", {"in": "cor", in2: "m", operator: "in", result: "cor2"});
  no(fi, "feComposite", {"in": "cab2", in2: "cor2", operator: "arithmetic", k1: 0, k2: 1, k3: 1, k4: 0, result: "junto"});
  no(fi, "feGaussianBlur", {"in": "junto", stdDeviation: 0.8, result: "liso"});   // arredonda os serrilhados
  var li = no(fi, "feComponentTransfer", {"in": "liso", result: "tin"});
  ["R", "G", "B"].forEach(function (c) { no(li, "feFunc" + c, {type: "linear", slope: 8, intercept: -3.5}); });
  no(fi, "feGaussianBlur", {"in": "SourceAlpha", stdDeviation: DURO[0], result: "alisado"});
  var du = no(fi, "feComponentTransfer", {"in": "alisado", result: "seco"});
  no(du, "feFuncA", {type: "linear", slope: 40, intercept: (-40 * DURO[1] + 0.5).toFixed(2)});
  no(fi, "feComposite", {"in": "tin", in2: "seco", operator: "in", result: "dela"});
  no(fi, "feMorphology", {"in": "seco", operator: "erode", radius: BORDA, result: "dentro"});
  no(fi, "feComposite", {"in": "seco", in2: "dentro", operator: "out", result: "aro"});
  no(fi, "feFlood", {"flood-color": "#000", result: "preto"});
  no(fi, "feComposite", {"in": "preto", in2: "aro", operator: "in", result: "borda"});
  var mg = no(fi, "feMerge", {});
  no(mg, "feMergeNode", {"in": "dela"}); no(mg, "feMergeNode", {"in": "borda"});
  var fd = no(defs, "filter", {id: id + "d", x: 0, y: 0, width: W, height: H, filterUnits: "userSpaceOnUse", "color-interpolation-filters": "sRGB"});
  var duo = no(fd, "feComponentTransfer", {});
  ["R", "G", "B"].forEach(function (c, n) { no(duo, "feFunc" + c, {type: "table", tableValues: I[n] + " " + P[n]}); });

  // o desenho: o papel, as linhas, ela em tinta e a palavra (tudo em preto e branco, as duas cores entram no fim);
  // por cima, o negativo (troca papel e tinta nos quadros piscando)
  var quadro = div(el, "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;overflow:hidden;opacity:0;filter:url(#" + id + "d)");
  var c0 = camera(0);
  var cam = div(quadro, "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;transform-origin:0 0;" +
                        "transform:translate(" + c0.x.toFixed(1) + "px," + c0.y.toFixed(1) + "px) scale(" + c0.s.toFixed(4) + ")");
  div(cam, "position:absolute;left:-120px;top:-120px;width:" + (W + 240) + "px;height:" + (H + 240) + "px;background:#fff");
  var sv = no(cam, "svg", {width: W, height: H, viewBox: "0 0 " + W + " " + H, style: "position:absolute;left:0;top:0;overflow:visible"});
  var grupos = [];
  for (var f = 0; f < T.n; f += 2) {          // linhas novas a cada 2 quadros, sempre do rosto daquele quadro
    var rr = rosto(T.t0 + f * QD), segura = f >= T.pisca, dec = segura ? Math.max(0, 1 - (f - T.pisca) / 8) : 1;
    grupos.push(no(sv, "path", {d: linhas(3 + f * 7, rr.x, rr.y, rr.rx * 1.24, rr.ry * 1.4, segura ? LINHAS.segura : LINHAS.densidade,
                                          segura ? 0.4 + 0.6 * dec : 1), fill: "#000", opacity: f ? 0 : 1}));
  }
  voce.style.cssText = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;filter:url(#" + id + "i)";
  cam.appendChild(voce);

  // a palavra: entre o queixo e a legenda (com o empurrão), senão acima da cabeça; do tamanho que cabe; medida quando
  // aparece (a fonte já carregou)
  var pal = null;
  if (txt) {
    var L = p._legenda || {}, cv = doc.createElement("canvas").getContext("2d");
    var queixo = c0.y + c0.s * (r0.y + r0.ry), cabeca = c0.y + c0.s * ((p._cabeca > 0 ? p._cabeca * H : r0.y - r0.ry));
    var baixo = Math.min(SEGURO[1] * H, L.centro ? L.centro * H - 1.2 * (L.px || 56) : SEGURO[1] * H);
    var M = null;
    var medida = function () {
      if (M) return M;
      cv.font = peso + " 100px " + fam;
      var larg = Math.max(1, cv.measureText(txt).width), porLarg = LARGURA / larg * 100;
      var vaoB = baixo - FOLGA - (queixo + FOLGA), vaoC = cabeca - FOLGA - (SEGURO[0] * H + FOLGA);
      var embaixo = vaoB / 0.74 >= Math.min(LETRA[0] * 1.4, porLarg) || vaoB >= vaoC;
      // a largura manda sempre (palavra comprida da fala nunca sai da área segura); o vão só até o menor tamanho
      var vao = embaixo ? vaoB : vaoC, f = Math.min(porLarg, Math.max(LETRA[0], Math.min(LETRA[1], vao / 0.74)));
      var cy = embaixo ? queixo + FOLGA + vao / 2 : SEGURO[0] * H + FOLGA + vao / 2;
      // a palavra mora dentro da câmera: desfaz o empurrão do 1º quadro pra cair nesse lugar da tela
      M = {f: f / c0.s, x: (W / 2 - c0.x) / c0.s, y: (cy - c0.y) / c0.s};
      return M;
    };
    // a letra tem 100 px e cresce pelo transform: o tamanho medido entra numa conta só, sem refazer a borda e a sombra
    pal = div(cam, "position:absolute;left:0;top:0;width:0;height:0;opacity:0");
    var tam = div(pal, "position:absolute;left:0;top:0;width:0;height:0;transform-origin:0 0");
    var letra = div(tam, "position:absolute;left:0;top:0;transform:translate(-50%,-50%);white-space:nowrap;font-family:" + fam + ";font-weight:" + peso +
                         ";font-size:100px;line-height:1;letter-spacing:-0.02em;color:#fff;paint-order:stroke fill;-webkit-text-stroke:" +
                         (200 * CONTORNO).toFixed(1) + "px #000;text-shadow:" + (100 * SOMBRA).toFixed(1) + "px " + (100 * SOMBRA).toFixed(1) + "px 0 #000");
    letra.textContent = txt;
    tl.set(pal, {x: function () { return medida().x; }, y: function () { return medida().y; }}, at(0));
    tl.set(tam, {scale: function () { return medida().f / 100; }}, at(0));
  }
  var neg = div(quadro, "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;background:#fff;mix-blend-mode:difference");

  // o movimento: entra seco no golpe, pisca, a palavra bate, segura até o corte
  // (a entrada acaba no próprio quadro do golpe: seco, junto com o som; num quadro que começa no golpe, no 2º quadro)
  tl.fromTo(quadro, {opacity: 0}, {opacity: 1, duration: 0.001, ease: "none", immediateRender: false}, Math.max(inicio, at(0) - 0.001));
  for (f = 1; f < T.n; f++) {
    var c = camera(f);
    tl.set(cam, {transform: "translate(" + c.x.toFixed(1) + "px," + c.y.toFixed(1) + "px) scale(" + c.s.toFixed(4) + ")"}, at(f));
  }
  grupos.forEach(function (g, j) {
    if (j) tl.set(g, {attr: {opacity: 1}}, at(2 * j));
    if (2 * j + 2 < T.n) tl.set(g, {attr: {opacity: 0}}, at(2 * j + 2));
  });
  var antes = 1;                 // negativo nos 2 primeiros, positivo nos 2 seguintes...; positivo quando a palavra bate
  for (f = 1; f <= T.pisca; f++) {
    var agora = f < T.pisca && Math.floor(f / T.vira) % 2 === 0 ? 1 : 0;
    if (agora !== antes) tl.set(neg, {opacity: agora}, at(f));
    antes = agora;
  }
  if (pal) {
    tl.set(pal, {opacity: 1, scale: CARIMBO[0]}, at(T.pisca));
    if (T.pisca + 1 < T.n) tl.set(pal, {scale: CARIMBO[1]}, at(T.pisca + 1));
    if (T.pisca + 2 < T.n) tl.set(pal, {scale: 1}, at(T.pisca + 2));
  }
  // o corpo começa abaixo do queixo dela em cada quadro (anda com ela)
  for (f = 2; f < T.n; f += 2) { var r2 = rosto(T.t0 + f * QD); tl.set(corte, {attr: {y: (r2.y + r2.ry * (1 + 2 * CORPO)).toFixed(0)}}, at(f)); }
};
})();
