/* Fileira de clones (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Mais
   cópias dela, menores, todas falando junto com ela, saem de trás dela em pares (primeiro o par de dentro, de trás dela;
   depois o de fora, de trás do de dentro) e ficam numa fileira atrás dela, um pouco acima dos olhos dela, como gente em pé
   lá atrás. Cada cópia é um pouco mais apagada e macia quanto mais pra fora, e some no corpo, logo abaixo do queixo (as mãos
   e o corpo dela nas cópias nunca aparecem). Perto do corte todas voltam juntas pra dentro dela, acelerando, e pousam um
   quadro antes do corte: o último quadro é só ela.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela (classe "original", que fica por baixo,
   a sala de verdade), ela recortada (classe "voce": de onde saem as cópias, no mesmo instante dela), o contorno de cima
   dela quadro a quadro (p._contorno: as cópias só aparecem acima dele, então passam atrás dela e da mão dela) e o rosto
   (p._rosto: a fileira anda com a cabeça dela quadro a quadro, e o tamanho e a distância saem do rosto). As cópias saem
   de um vídeo só, por um filtro (cada uma é a mesma imagem dela deslocada, com o brilho e o desfoque dela), então todas
   têm o mesmo tamanho: uma fileira, não uma perspectiva. Sons: um sopro por par que sai, o sopro da volta e o encaixe
   (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro, então a prévia e o vídeo batem).
   params: sons. Só tweens na `tl` (tl.set quadro a quadro, um por elemento e por quadro).
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var ESCALA = 0.36;            // o tamanho das cópias, em vezes o tamanho dela (todas iguais: uma fileira atrás dela)
  var DIST = [1.55, 2.45];      // onde fica a cabeça de cada cópia, de cada lado (a de dentro, a de fora): em meias-larguras
                                // do rosto dela, contadas do meio do rosto
  var SOBE = [0.12, 0.3];       // quanto a cabeça de cada cópia fica mais alta que os olhos dela (meias-larguras do rosto):
                                // como gente em pé lá atrás, e a de fora
                                // aparece por cima do ombro da de dentro
  var BRILHO = [0.9, 0.76];     // o brilho de cada cópia (as de fora mais apagadas, como mais longe da luz)
  var MACIO = [0.6, 1.1];       // px na tela: o desfoque de lente de cada cópia
  var SAI = [0.22, 0.58];       // s: quando cada par começa a sair (o de dentro de trás dela; o de fora de trás do de dentro)
  var DESLIZA = 0.3;            // s que um par leva pra sair (rápido no começo, assentando)
  var VOLTA = 0.34;             // s da volta: todas juntas, acelerando, pra dentro dela
  var ESCALONA = 0.03;          // s: as de fora começam a volta um tiquinho antes (todas pousam juntas)
  var REF = 2.4;                // s: o quadro em que os tempos acima valem; num quadro mais curto tudo encolhe junto
  var SOME = [-0.06, 0.75];     // alturas de rosto abaixo do queixo: as cópias somem nesse degradê, longo e macio (as mãos
                                // delas já bem apagadas; a sala clara não mostra uma linha onde o corpo acaba)
  var CURVA = 1.8;              // o jeito do degradê: mais que 1 apaga rápido no começo e tem um rabo longo
  var BORRA = 0.5;              // o rastro do movimento: a fração do quanto a cópia anda de um quadro pro outro
  var CABELO = 1.25;            // meias-larguras do rosto: até aí do meio da cabeça é ela (a cabeça e o cabelo), e as cópias
                                // passam sempre atrás
  var TOPO = 0.12;              // fração da tela: a área segura do Instagram em cima (a cabeça das cópias não passa dela)
  var PARADO = 30;              // px: longe da cabeça, o contorno dela só corta as cópias quando sobe isso acima do que fica
                                // parado ali (a mão que sobe passa na frente delas; o encosto da poltrona, não)
  var MARGEM = 16;              // px: a cabeça de cada cópia fica inteira na tela, com essa folga; a que não cabe nem um pouco
                                // mais perto da de dentro não entra
  var SUAVIZA = 2;              // medidas do rosto de cada lado na média (a fileira anda com a cabeça sem tremer)
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos: a mesma conta pro movimento e pros sons (só pela duração do quadro, então a prévia e o vídeo batem)
  function tempos(duracao) {
    var k = Math.max(0.05, Math.min(1, duracao / REF));
    var pousa = Math.max(2 * QD, Math.round((duracao - 2 * QD) * 30) / 30);   // pousadas: o último quadro é só ela
    var sai = SAI.map(function (s) { return s * k; }), desliza = DESLIZA * k;
    var volta = Math.max(pousa - VOLTA * k, sai[1] + desliza);
    return {k: k, sai: sai, desliza: desliza, volta: volta, pousa: Math.max(pousa, volta + 2 * QD)};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["fileira-clones"] = function (p, inicio, duracao) {
    var T = tempos(duracao);
    return [[inicio + T.sai[0], "sai.wav"], [inicio + T.sai[1], "sai.wav"],
            [inicio + Math.max(0, T.pousa - 0.26), "volta.wav"], [inicio + T.pousa - 0.02, "encaixe.wav"]];
  };

  function mediana(v) { v = v.slice().sort(function (a, b) { return a - b; }); return v[v.length >> 1]; }
  function sai3(u) { return 1 - Math.pow(1 - u, 3); }
  function acelera(u) { return u <= 0 ? 0 : Math.pow(2, 10 * (u - 1)); }

window.EFEITOS["fileira-clones"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (sala) sala.style.opacity = 0;
  if (!orig || !voce) return;
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  orig.style.cssText = CHEIA + "object-fit:cover;";
  var R = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  var CH = (p._contorno || []).filter(function (c) { return c && c[1] && c[1].length; });
  // sem o rosto ou o contorno dela no quadro: o vídeo dela como está (sem eles as cópias não sabem onde ficar nem por onde
  // passar atrás dela, e cairiam em cima dela)
  if (!R.length || !CH.length) { voce.style.opacity = 0; return; }
  var T = tempos(duracao), nq = Math.round(duracao * 30);

  // a cabeça dela no tempo t (s do quadro), suavizada; o tamanho pelo rosto do quadro todo
  var RS = R.map(function (x, i) {
    var a = Math.max(0, i - SUAVIZA), b = Math.min(R.length - 1, i + SUAVIZA), sx = 0, sy = 0;
    for (var j = a; j <= b; j++) { sx += R[j][1]; sy += R[j][2]; }
    return [x[0] - inicio, sx / (b - a + 1) * W, sy / (b - a + 1) * H];
  });
  function cabeca(t) {
    var k = 0; while (k + 1 < RS.length && RS[k + 1][0] <= t) k++;
    var a = RS[k], b = RS[Math.min(k + 1, RS.length - 1)], u = b[0] > a[0] ? Math.max(0, Math.min(1, (t - a[0]) / (b[0] - a[0]))) : 0;
    return [a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
  }
  var mw = mediana(R.map(function (x) { return x[3] * W; }));             // meia-largura do rosto, px
  var fh = mediana(R.map(function (x) { return 2 * x[4] * H; }));         // altura do rosto, px
  var queixo = mediana(R.map(function (x) { return (x[2] + x[4]) * H; }));
  var s = ESCALA, meia = s * mw * 1.1;                                     // meia-largura da cabeça de uma cópia, com o cabelo
  var xs = RS.map(function (r) { return r[1]; }), xmin = Math.min.apply(null, xs), xmax = Math.max.apply(null, xs);
  var teto = Math.max(0, Math.min.apply(null, RS.map(function (r) { return r[2]; })) - 0.55 * s * fh - TOPO * H);   // a cabeça das cópias
                                                                         // nunca passa da área segura de cima

  // as cópias: de cada lado, a de dentro e a de fora; a cabeça inteira na tela o quadro todo (a de fora chega mais perto
  // da de dentro pra caber; se nem assim, fica de fora)
  var copias = [];
  [-1, 1].forEach(function (sd) {
    var livre = sd > 0 ? W - MARGEM - meia - xmax : xmin - MARGEM - meia, antes = 0;
    DIST.forEach(function (D, k) {
      var d = Math.min(D * mw, livre);
      if (d < (k ? antes + 1.25 * meia : 0.9 * D * mw) || (k && copias.filter(function (c) { return c.sd === sd; }).length < k)) return;
      copias.push({sd: sd, k: k, d: d, de: antes});
      antes = d;
    });
  });
  if (!copias.length) { voce.style.opacity = 0; return; }
  copias.sort(function (a, b) { return b.k - a.k || a.sd - b.sd; });      // as de fora por baixo das de dentro

  // o filtro: cada cópia é ela deslocada, macia e mais apagada; somem antes de sair e depois de voltar
  var id = "fileira-clones-" + Math.round(inicio * 1000), svg = doc.createElementNS(NS, "svg");
  svg.setAttribute("width", "0"); svg.setAttribute("height", "0"); svg.style.cssText = "position:absolute;left:0;top:0";
  var f = doc.createElementNS(NS, "filter");
  [["id", id], ["filterUnits", "userSpaceOnUse"], ["x", 0], ["y", -100], ["width", 3 * W], ["height", H + 200],
   ["color-interpolation-filters", "sRGB"]].forEach(function (a) { f.setAttribute(a[0], a[1]); });
  function no(pai, tag, at) {
    var n = doc.createElementNS(NS, tag);
    for (var k in at) n.setAttribute(k, at[k]);
    pai.appendChild(n);
    return n;
  }
  copias.forEach(function (c, i) {
    c.off = no(f, "feOffset", {"in": "SourceGraphic", dx: 0, dy: 0, result: "o" + i});
    c.blur = no(f, "feGaussianBlur", {"in": "o" + i, stdDeviation: (MACIO[c.k] / s).toFixed(2) + " " + (MACIO[c.k] / s).toFixed(2), result: "b" + i});
    var ct = no(f, "feComponentTransfer", {"in": "b" + i, result: "c" + i});
    ["feFuncR", "feFuncG", "feFuncB"].forEach(function (fn) { no(ct, fn, {type: "linear", slope: BRILHO[c.k], intercept: 0}); });
    c.alfa = no(ct, "feFuncA", {type: "linear", slope: 0, intercept: 0});
  });
  var junta = no(f, "feMerge", {});
  copias.forEach(function (c, i) { no(junta, "feMergeNode", {"in": "c" + i}); });
  no(svg, "defs", {}).appendChild(f);
  el.appendChild(svg);

  // as folhas: o corte acima do contorno dela (tela) > a fileira que anda com a cabeça > o filtro e o degradê do corpo
  // (3 telas de largura, pras cópias de fora não serem cortadas) > ela recortada
  var corte = doc.createElement("div"); corte.style.cssText = CHEIA; el.appendChild(corte);
  var anda = doc.createElement("div"); anda.style.cssText = CHEIA + "transform-origin:0 0;will-change:transform;"; corte.appendChild(anda);
  // o que o recorte acha que é ela e fica parado o quadro todo longe da cabeça (o encosto da poltrona ou do sofá, uma
  // linha reta) não corta as cópias: lá elas somem sozinhas no degradê do corpo, nunca num corte seco
  var NB = CH[0][1].length, FX = W / NB, fixo = [];
  for (var j = 0; j < NB; j++) {
    var v = CH.map(function (m) { return m[1][j] * H; }).sort(function (a, b) { return a - b; });
    fixo.push(v[Math.floor(0.9 * (v.length - 1))]);
  }
  var y1 = queixo + SOME[1] * fh, y0 = queixo + SOME[0] * fh, paradas = [];
  for (var j = 0; j <= 12; j++) {
    var u = j / 12;
    paradas.push("rgba(0,0,0," + Math.pow(1 - u, CURVA).toFixed(3) + ") " + (y0 + (y1 - y0) * u).toFixed(0) + "px");
  }
  var mascara = "linear-gradient(to bottom, " + paradas.join(", ") + ")";
  var filtro = doc.createElement("div");
  filtro.style.cssText = "position:absolute;left:" + (-W) + "px;top:0;width:" + 3 * W + "px;height:" + H + "px;filter:url(#" + id + ");" +
    "-webkit-mask-image:" + mascara + ";mask-image:" + mascara + ";";
  anda.appendChild(filtro);
  filtro.appendChild(voce);
  voce.style.cssText = "position:absolute;left:" + W + "px;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;";

  // onde cada cópia está no tempo t (px na tela, pra fora) e se aparece
  function pose(c, t) {
    var a = T.sai[c.k], v = T.volta - ESCALONA * T.k * c.k;
    if (t >= T.pousa - 1e-6) return {x: 0, ve: false};
    if (t >= v) return {x: c.d * (1 - acelera((t - v) / (T.pousa - v))), ve: true};
    if (t < a - 1e-6) return {x: c.de, ve: false};
    return {x: c.de + (c.d - c.de) * sai3(Math.min(1, (t - a + QD) / T.desliza)), ve: true};   // o 1º quadro já andou
  }
  // o contorno de cima dela no tempo t: a mais alta das duas medidas em volta (nunca uma cópia por cima do cabelo dela)
  function recorte(t) {
    var k = 0; while (k + 1 < CH.length && CH[k + 1][0] <= t) k++;
    var a = CH[k][1], b = CH[Math.min(k + 1, CH.length - 1)][1], hx = cabeca(t)[0], L = a.map(function (y, j) {
      y = Math.min(y, b[j]) * H;      // perto da cabeça, sempre ela; longe, só o que sobe acima do que fica parado (a mão)
      return Math.abs((j + 0.5) * FX - hx) < CABELO * mw || y < fixo[j] - PARADO ? y : H;
    });
    var pts = ["0px 0px", W + "px 0px"];
    for (var j = NB; j >= 0; j--) pts.push((j * FX).toFixed(1) + "px " + Math.min(L[Math.max(0, j - 1)], L[Math.min(NB - 1, j)]).toFixed(1) + "px");
    return "polygon(" + pts.join(", ") + ")";
  }

  // quadro a quadro: a fileira com a cabeça, o corte e cada cópia (só o que muda)
  var antes = {};
  function poe(chave, alvo, v, f) {
    var js = JSON.stringify(v);
    if (antes[chave] === js) return;
    if (antes[chave] === undefined) tl.fromTo(alvo, v, Object.assign({duration: QD, ease: "none", immediateRender: true}, v), inicio + f / 30);
    else tl.set(alvo, v, inicio + f / 30);
    antes[chave] = js;
  }
  for (var q = 0; q <= nq; q++) {
    var t = q / 30, h = cabeca(t);
    poe("anda", anda, {x: +((1 - s) * h[0]).toFixed(1), y: +((1 - s) * h[1]).toFixed(1), scale: s}, q);
    poe("corte", corte, {clipPath: recorte(t)}, q);
    copias.forEach(function (c, i) {
      var o = pose(c, t), vel = Math.abs(pose(c, t + QD / 2).x - pose(c, t - QD / 2).x);
      var mb = Math.max(MACIO[c.k], vel * BORRA * 0.42) / s, mc = MACIO[c.k] / s;
      var sobe = c.d > 0 ? Math.min(SOBE[c.k] * mw, teto) * Math.max(0, Math.min(1, o.x / c.d)) : 0;
      poe("o" + i, c.off, {attr: {dx: +(c.sd * o.x / s).toFixed(1), dy: +(-sobe / s).toFixed(1)}}, q);
      poe("b" + i, c.blur, {attr: {stdDeviation: mb.toFixed(2) + " " + mc.toFixed(2)}}, q);
      poe("a" + i, c.alfa, {attr: {slope: o.ve ? 1 : 0}}, q);
    });
  }
};
})();
