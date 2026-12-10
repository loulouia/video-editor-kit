/* Número no ar (Amanda, 2026-12-06; camada "tela"; base: a lógica de um efeito do Reel kit, reescrita aqui). Um número
   é desenhado no ar ao lado da cabeça dela, como um dedo riscando o vidro com um lápis de cera: o primeiro traço sobe
   devagar (o dedo subindo), os outros saem rápidos (a chicotada da mão), e o risco é seco, com falhas e grão de cera. Em
   cima do número, as palavras pequenas que ela escreveu entram uma a uma, de baixo pra cima. Perto do corte o risco seca
   (as falhas crescem até sumir) e tudo sai um quadro antes do corte.
   O número fica do lado com mais espaço, fora do rosto, e anda com a cabeça dela quadro a quadro pelo rosto que o motor
   manda (params._rosto: o mesmo do vídeo, com o zoom de cada corte); se o zoom aperta o espaço, ele diminui pra caber na
   área segura e nunca encosta no rosto. Sons: o risco do primeiro traço, a chicotada dos outros e um tique por linha de
   palavras (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, a página toca na prévia).
   params: texto (o número, de 0 a 99), frase (as palavras pequenas, opcional), fonte (o motor manda _familia e _peso),
   cor (do risco e das palavras), _rosto ([[t, cx, cy, rx, ry]] em fração da tela). Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var ALTO = 1.7;               // a altura do número em relação à metade da altura do rosto (1,7 = um pouco menos que o rosto)
  var LARG = 0.62;              // a largura de um algarismo em relação à altura dele (o "1" usa LARG_UM)
  var LARG_UM = 0.5;
  var ENTRE = 0.12;             // o vão entre dois algarismos, em relação à altura
  var AFASTA = 0.14;            // o vão entre o rosto e o número, em relação à metade da largura do rosto
  var DESCE = 0.25;             // o meio do número fica um pouco abaixo do meio do rosto (em metades da altura do rosto)
  var LINHA = 0.075;            // a espessura do risco em relação à largura do rosto
  var FAIXAS = 9;               // os fios de cera que formam o risco (as falhas correm ao longo deles)
  var TREME = 1.6;              // px: o quanto o risco ondula, como à mão
  var GRAO = [0.32, 3, 5, -1.15];   // o grão da cera: finura, camadas, contraste e quanto aparece (-1,15 = falhas pequenas)
  var CONTORNO = [5, 0.45];     // px e força: a sombra em volta do risco (escura no risco claro, clara no escuro), pra ler em qualquer parede
  var SECO = -5;                // o grão no fim: o risco seca até sumir
  var LETRA = 52;               // px: o maior tamanho das palavras pequenas (diminui pra caber)
  var VAO_LETRA = 28;           // px entre o número e a linha de palavras de baixo
  var LINHAS = 3;               // no máximo tantas linhas de palavras
  var SEGURO = [0.084, 0.12, 0.916, 0.892];   // a área segura do editor (config.AREA_SEGURA): nada sai dela
  var BAIXO = 0.6;              // fração da tela: o número nunca desce disso (onde a legenda costuma ficar)
  var TEMPOS = {comeca: 0.2, sobe: [0.32, 0.14], chicote: [0.1, 0.08], pausa: 0.1, entre: 0.1,
                palavras: 0.15, cada: 0.25, sobe_palavra: 0.16, segura: 0.3, seca: 0.32};
                                // s: o começo; o 1º traço de cada algarismo (base + por altura de traço); os outros traços
                                // (a chicotada); a pausa antes da chicotada; entre dois algarismos; as palavras depois do
                                // número, uma a cada `cada`, subindo em `sobe_palavra`; o mínimo parado; e a secagem no fim
                                // (em quadro curto tudo encolhe junto e acaba um quadro antes do corte)
  var W = 1080, H = 1920, NS = "http://www.w3.org/2000/svg", QD = 1 / 30;

  // os algarismos à mão, em traços na ordem em que se escreve (x e y de 0 a 1; o 3º valor 1 = um canto, sem curva)
  var DIG = {
    "0": [[[0.55, 0.02], [0.2, 0.14], [0.06, 0.5], [0.22, 0.9], [0.55, 1], [0.86, 0.85], [0.95, 0.45], [0.78, 0.1], [0.5, 0], [0.32, 0.08]]],
    "1": [[[0.58, 1], [0.6, 0.5], [0.66, 0]], [[0.66, 0], [0.42, 0.15], [0.12, 0.3]]],
    "2": [[[0.1, 0.25], [0.3, 0.04], [0.6, 0], [0.86, 0.16], [0.82, 0.42], [0.5, 0.7], [0.06, 0.98, 1], [0.5, 0.97], [0.95, 0.95]]],
    "3": [[[0.12, 0.12], [0.45, 0], [0.8, 0.1], [0.8, 0.3], [0.42, 0.47, 1], [0.82, 0.6], [0.88, 0.85], [0.5, 1], [0.1, 0.88]]],
    "4": [[[0.66, 0], [0.35, 0.4], [0.04, 0.7, 1], [0.5, 0.69], [0.98, 0.66]], [[0.74, 0.28], [0.72, 0.65], [0.7, 1]]],
    "5": [[[0.24, 0.03], [0.16, 0.46, 1], [0.5, 0.38], [0.86, 0.54], [0.84, 0.84], [0.48, 1], [0.1, 0.9]], [[0.24, 0.03], [0.88, 0]]],
    "6": [[[0.78, 0.04], [0.42, 0.2], [0.14, 0.6], [0.24, 0.94], [0.58, 1], [0.86, 0.8], [0.72, 0.54], [0.4, 0.54], [0.16, 0.72]]],
    "7": [[[0.06, 0.04], [0.5, 0.02], [0.94, 0, 1], [0.62, 0.45], [0.38, 1]]],
    "8": [[[0.52, 0.47], [0.84, 0.27], [0.72, 0.03], [0.34, 0.02], [0.18, 0.24], [0.5, 0.47], [0.86, 0.7], [0.76, 0.97], [0.3, 0.98], [0.14, 0.72], [0.52, 0.47]]],
    "9": [[[0.84, 0.22], [0.6, 0.02], [0.24, 0.07], [0.16, 0.33], [0.48, 0.46], [0.84, 0.24, 1], [0.8, 0.6], [0.68, 1]]]
  };

  function numero(p) { var n = String(p.texto || "").replace(/[^0-9]/g, "").slice(0, 2); return n || "1"; }
  function palavras(p) {
    var f = String(p.frase || "").trim();
    if (!f) return [];
    var l = /[,\/]/.test(f) ? f.split(/[,\/]/) : f.split(/\s+/);
    return l.map(function (x) { return x.trim(); }).filter(Boolean).slice(0, LINHAS);
  }
  function hash(i) { var r = Math.sin(i * 12.9898 + 4.1) * 43758.5453; return r - Math.floor(r); }   // sempre igual (sem sorteio)

  // a linha à mão: Catmull-Rom pelos pontos, reta nos cantos, e depois os pontos a cada `passo` px
  function curva(pts) {
    var runs = [[pts[0]]], out = [];
    for (var i = 1; i < pts.length; i++) { runs[runs.length - 1].push(pts[i]); if (pts[i][2] && i < pts.length - 1) runs.push([pts[i]]); }
    runs.forEach(function (r) {
      for (var j = 0; j < r.length - 1; j++) {
        var a = r[Math.max(0, j - 1)], b = r[j], c = r[j + 1], d = r[Math.min(r.length - 1, j + 2)];
        for (var k = 0; k < 12; k++) {
          var t = k / 12, t2 = t * t, t3 = t2 * t;
          out.push([0.5 * (2 * b[0] + (-a[0] + c[0]) * t + (2 * a[0] - 5 * b[0] + 4 * c[0] - d[0]) * t2 + (-a[0] + 3 * b[0] - 3 * c[0] + d[0]) * t3),
                    0.5 * (2 * b[1] + (-a[1] + c[1]) * t + (2 * a[1] - 5 * b[1] + 4 * c[1] - d[1]) * t2 + (-a[1] + 3 * b[1] - 3 * c[1] + d[1]) * t3)]);
        }
      }
    });
    out.push(pts[pts.length - 1]);
    return out;
  }
  function reamostra(pts, passo) {
    var out = [pts[0]], resto = 0;
    for (var i = 1; i < pts.length; i++) {
      var a = pts[i - 1], b = pts[i], d = Math.hypot(b[0] - a[0], b[1] - a[1]), s = passo - resto;
      while (s <= d) { out.push([a[0] + (b[0] - a[0]) * s / d, a[1] + (b[1] - a[1]) * s / d]); s += passo; }
      resto = d - (s - passo);
    }
    out.push(pts[pts.length - 1]);
    return out;
  }
  function comprimento(pts) { var L = 0; for (var i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); return L; }

  // os traços do número, em unidades da altura (x já com a largura de cada algarismo): [{pts, alg, prim}]
  function tracos(p) {
    var n = numero(p), x = 0, out = [];
    for (var i = 0; i < n.length; i++) {
      var lg = n[i] === "1" ? LARG_UM : LARG;
      DIG[n[i]].forEach(function (s, j) { out.push({pts: s.map(function (q) { return [x + q[0] * lg, q[1], q[2]]; }), alg: i, prim: j === 0}); });
      x += lg + ENTRE;
    }
    return {lista: out, larg: x - ENTRE};
  }

  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto e acaba antes do corte
  function tempos(p, inicio, duracao) {
    var tr = tracos(p).lista, t = TEMPOS.comeca, ev = [];
    tr.forEach(function (s, i) {
      var L = comprimento(curva(s.pts));
      if (i && s.prim) t += TEMPOS.entre;
      if (!s.prim) t += TEMPOS.pausa;
      var d = s.prim ? TEMPOS.sobe[0] + TEMPOS.sobe[1] * L : TEMPOS.chicote[0] + TEMPOS.chicote[1] * L;
      ev.push([t, d, s.prim]); t += d;
    });
    var pal = palavras(p).map(function (_, i) { return t + TEMPOS.palavras + i * TEMPOS.cada; });
    var fim = (pal.length ? pal[pal.length - 1] + TEMPOS.sobe_palavra : t) + TEMPOS.segura + TEMPOS.seca;
    var k = Math.min(1, Math.max(duracao - QD, 0.1) / fim), ultimo = inicio + Math.max(duracao - QD, 0.1);
    return {tracos: ev.map(function (e) { return [inicio + e[0] * k, e[1] * k, e[2]]; }),
            palavras: pal.map(function (x) { return inicio + x * k; }), sobe: TEMPOS.sobe_palavra * k,
            seca: [ultimo - TEMPOS.seca * k, ultimo]};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["numero-no-ar"] = function (p, inicio, duracao) {
    var T = tempos(p, inicio, duracao);
    return T.tracos.map(function (e) { return [e[0], e[2] ? "risco.wav" : "chicote.wav"]; })
      .concat(T.palavras.map(function (t) { return [t, "tique.wav"]; }));
  };

  // a cabeça dela ao longo do quadro (params._rosto), em px da tela; sem rosto, um lugar de fábrica no meio, no começo do quadro
  function rostos(p, inicio) {
    var r = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
    if (!r.length) r = [[inicio, 0.5, 0.33, 0.13, 0.1]];
    return r.map(function (x) { return {t: x[0], x: x[1] * W, y: x[2] * H, rx: x[3] * W, ry: x[4] * H}; });
  }

window.EFEITOS["numero-no-ar"] = function (el, p, inicio, duracao, tl) {
  var R = rostos(p, inicio), c0 = R[0], T = tempos(p, inicio, duracao), id = "nn" + Math.round(inicio * 1000);
  var cor = /^#[0-9A-Fa-f]{6}$/.test(p.cor || "") ? p.cor : "#FFFFFF", pal = palavras(p);
  var fam = p._familia ? '"' + p._familia + '"' : "sans-serif", peso = p._peso || 700;
  var doc = el.ownerDocument, cx = doc.createElement("canvas").getContext("2d");
  function medir(t, px) { cx.font = peso + " " + px + "px " + fam; return cx.measureText(t).width || px * 0.58 * t.length; }
  function no(tag, a, pai) { var n = doc.createElementNS(NS, tag); for (var k in a) n.setAttribute(k, a[k]); if (pai) pai.appendChild(n); return n; }

  // o tamanho, pelo rosto do começo do quadro (o desenho fica em px "de casa" e o grupo segue a cabeça)
  var A = ALTO * c0.ry, TR = tracos(p), larg = TR.larg * A, esp = Math.max(12, Math.min(36, LINHA * 2 * c0.rx));
  var lado = (SEGURO[2] * W - (c0.x + c0.rx * (1 + AFASTA))) >= ((c0.x - c0.rx * (1 + AFASTA)) - SEGURO[0] * W) ? 1 : -1;
  function dentro(r) { return r.x + lado * r.rx * (1 + AFASTA); }                       // a beirada do número do lado do rosto
  function espaco(r) { return lado > 0 ? SEGURO[2] * W - dentro(r) : dentro(r) - SEGURO[0] * W; }
  var aperto = Math.min.apply(null, R.filter(function (r) { return r.t >= inicio - 1e-3 && r.t <= inicio + duracao + 1e-3; })
    .map(espaco).concat([espaco(c0)]));                                               // o menor espaço do quadro (com o zoom)
  var largPal = pal.length ? Math.max(larg, aperto) : larg;                            // a largura das palavras: cabe no aperto
  var altPal = pal.length ? VAO_LETRA + pal.length * LETRA * 1.12 : 0;

  // o lugar pelo que o editor dá (camada "tela": a tela inteira em px), nunca pelo que o navegador mede
  var x0 = parseFloat(el.style.left) / 100 * W || 0, y0 = parseFloat(el.style.top) / 100 * H || 0;
  var svg = no("svg", {viewBox: "0 0 " + W + " " + H});
  var n = parseInt(cor.slice(1), 16), clara = (0.2126 * (n >> 16 & 255) + 0.7152 * (n >> 8 & 255) + 0.0722 * (n & 255)) / 255 > 0.5;
  svg.style.cssText = "position:absolute;left:" + (-x0) + "px;top:" + (-y0) + "px;width:" + W + "px;height:" + H + "px;overflow:visible;" +
                      "filter:drop-shadow(0 0 " + CONTORNO[0] + "px rgba(" + (clara ? "0,0,0," : "255,255,255,") + CONTORNO[1] + "))";
  var defs = no("defs", {}, svg), segue = no("g", {}, svg), segueP = no("g", {}, svg);   // o número e as palavras (cada um com o seu tamanho)

  // o grão da cera: um ruído fino que come o risco aqui e ali; perto do corte ele come tudo (o risco seca)
  var mx = -esp * 2, my = -esp * 2, mw = larg + esp * 4, mh = A + esp * 4;
  var fg = no("filter", {id: id + "g", filterUnits: "userSpaceOnUse", x: mx, y: my, width: mw, height: mh, "color-interpolation-filters": "sRGB"}, defs);
  no("feTurbulence", {type: "fractalNoise", baseFrequency: GRAO[0], numOctaves: GRAO[1], seed: 7, result: "n"}, fg);
  no("feColorMatrix", {"in": "n", type: "matrix", values: "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1 0 0 0 0", result: "a"}, fg);
  var ct = no("feComponentTransfer", {"in": "a", result: "dente"}, fg);
  var funcA = no("feFuncA", {type: "linear", slope: GRAO[2], intercept: GRAO[3]}, ct);
  no("feComposite", {"in": "SourceGraphic", in2: "dente", operator: "in"}, fg);
  var tinta = no("g", {filter: "url(#" + id + "g)"}, segue);

  // cada traço: fios de cera lado a lado (cada um com as suas falhas), que aparecem atrás de uma máscara que corre o traço
  TR.lista.forEach(function (s, i) {
    var pts = reamostra(curva(s.pts).map(function (q) { return [q[0] * A, q[1] * A]; }), 3), n = pts.length, L = 0, arc = [0];
    for (var j = 1; j < n; j++) { L += Math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1]); arc.push(L); }
    var nor = pts.map(function (q, j) {
      var a = pts[Math.max(0, j - 2)], b = pts[Math.min(n - 1, j + 2)], dx = b[0] - a[0], dy = b[1] - a[1], m = Math.hypot(dx, dy) || 1;
      return [-dy / m, dx / m];
    });
    // a força do dedo: o 1º traço começa leve e firma no fim; a chicotada sai firme e afina na ponta
    var forca = arc.map(function (a) {
      var u = a / Math.max(L, 1), f = s.prim ? 0.34 + 0.62 * Math.min(1, u / 0.8) + 0.08 * Math.sin(a / 41 + 0.7) : 0.92 - 0.45 * u;
      f *= Math.min(1, a / 30 + 0.3);
      if (!s.prim) f *= Math.min(1, (L - a) / 40 + 0.15);
      return Math.max(0.05, Math.min(1, f));
    });
    var ond = arc.map(function (a) { return TREME * (0.6 * Math.sin(a / 37 + i * 2.1) + 0.4 * Math.sin(a / 13 + i)); });
    function caminho(lat) {
      var d = "";
      for (var j = 0; j < n; j++) {
        var h = esp / 2 * (0.3 + 0.7 * forca[j]) * lat + ond[j];
        d += (j ? " L " : "M ") + (pts[j][0] + nor[j][0] * h).toFixed(1) + " " + (pts[j][1] + nor[j][1] * h).toFixed(1);
      }
      return d;
    }
    var mk = no("mask", {id: id + "m" + i, maskUnits: "userSpaceOnUse", x: mx, y: my, width: mw, height: mh}, defs);
    var corre = no("path", {d: caminho(0), fill: "none", stroke: "#FFFFFF", "stroke-width": (esp * 1.6 + 4).toFixed(1),
      "stroke-linecap": "butt", "stroke-linejoin": "round", pathLength: 1, "stroke-dasharray": "1 1", "stroke-dashoffset": 1}, mk);
    var g = no("g", {mask: "url(#" + id + "m" + i + ")"}, tinta);
    for (var b = 0; b < FAIXAS; b++) {
      var lat = -1 + 2 * b / (FAIXAS - 1) + (hash(b + 9 * i) - 0.5) * 0.08, borda = Math.abs(lat), dash = [];
      for (var q = 0; q < 16; q++) {          // as falhas: fios do meio quase inteiros, os da beirada secos e picados
        dash.push(((10 + 90 * Math.pow(1 - borda, 2)) * (0.45 + hash(q * 3 + b * 31 + i * 7))).toFixed(1),
                  ((2 + 10 * borda) * (0.45 + hash(q * 5 + b * 17 + i * 3))).toFixed(1));
      }
      no("path", {d: caminho(lat), fill: "none", stroke: cor, "stroke-width": (esp / FAIXAS * 2).toFixed(2), "stroke-linecap": "round",
        "stroke-linejoin": "round", "stroke-dasharray": dash.join(" "), "stroke-dashoffset": (hash(b + i) * 60).toFixed(1),
        opacity: (1 - 0.25 * borda * borda).toFixed(2)}, g);
    }
    var e = T.tracos[i];
    tl.fromTo(corre, {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: e[1],
      ease: s.prim ? "power2.inOut" : "power3.out", immediateRender: false}, e[0]);
  });

  // as palavras pequenas: em cima do número, alinhadas na beirada do lado do rosto, abrindo pro lado de fora
  // (x = 0 é essa beirada e y = 0 o topo do número)
  var texto = pal.map(function (w, i) {
    var base = -VAO_LETRA - (pal.length - 1 - i) * LETRA * 1.12;
    var cp = no("clipPath", {id: id + "c" + i}, defs);
    no("rect", {x: lado > 0 ? -10 : -largPal - 10, y: (base - LETRA * 1.05).toFixed(1), width: largPal + 20, height: (LETRA * 1.35).toFixed(1)}, cp);
    var gg = no("g", {"clip-path": "url(#" + id + "c" + i + ")"}, segueP);
    var t = no("text", {x: 0, y: (base + LETRA * 1.2).toFixed(1), fill: cor, "font-family": fam.replace(/"/g, "'"),
      "font-weight": peso, "font-size": LETRA, "text-anchor": lado > 0 ? "start" : "end"}, gg);
    t.textContent = w;
    return {t: t, base: base};
  });
  el.appendChild(svg);

  // o tamanho das palavras, medido quando a primeira aparece (com a fonte já carregada): a maior que cabe
  var F = null;
  function tamanho() {
    if (F) return F;
    var maior = Math.max.apply(null, pal.map(function (w) { return medir(w, 100); }).concat([1]));
    F = Math.max(22, Math.min(LETRA, largPal / maior * 100 * 0.97));
    return F;
  }
  texto.forEach(function (o, i) {
    var t0 = T.palavras[i];
    tl.set(o.t, {attr: {"font-size": function () { return tamanho().toFixed(1); }}}, t0 - QD);
    tl.fromTo(o.t, {attr: {y: (o.base + LETRA * 1.2).toFixed(1)}}, {attr: {y: o.base.toFixed(1)}, duration: T.sobe,
      ease: "power3.out", immediateRender: false}, t0);
  });

  // a cabeça dela, quadro a quadro: o número fica ao lado dela, cresce com o zoom e diminui se o espaço apertar; as
  // palavras ficam em cima dele, com o tamanho que cabe
  R.forEach(function (r) {
    if (r.t < inicio - 1e-3 || r.t > inicio + duracao + 1e-3) return;
    var zoom = (r.rx / c0.rx + r.ry / c0.ry) / 2, sc = Math.max(0.3, Math.min(zoom, espaco(r) / larg));
    var sp = Math.max(0.3, Math.min(zoom, espaco(r) / largPal));
    var X = lado > 0 ? dentro(r) : dentro(r) - larg * sc, Y = r.y + DESCE * r.ry - A * sc / 2;
    Y = Math.max(Y, SEGURO[1] * H + altPal * sp);
    Y = Math.min(Y, BAIXO * H - A * sc);
    tl.set(segue, {attr: {transform: "translate(" + X.toFixed(1) + " " + Y.toFixed(1) + ") scale(" + sc.toFixed(4) + ")"}}, r.t);
    if (pal.length) tl.set(segueP, {attr: {transform: "translate(" + dentro(r).toFixed(1) + " " + Y.toFixed(1) + ") scale(" + sp.toFixed(4) + ")"}}, r.t);
  });

  // perto do corte: o risco seca (o grão come tudo) e as palavras somem junto; nada fica no último quadro
  tl.fromTo(funcA, {attr: {intercept: GRAO[3]}}, {attr: {intercept: SECO}, duration: T.seca[1] - T.seca[0], ease: "power1.in",
    immediateRender: false}, T.seca[0]);
  texto.forEach(function (o) {
    tl.fromTo(o.t, {opacity: 1}, {opacity: 0, duration: T.seca[1] - T.seca[0], ease: "power1.in", immediateRender: false}, T.seca[0]);
  });
};
})();
