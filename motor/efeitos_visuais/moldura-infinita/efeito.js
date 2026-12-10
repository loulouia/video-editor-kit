/* Moldura infinita (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). O
   vídeo dela vira um quadro pendurado na parede atrás dela, e dentro dele outro, e outro: ela falando em todos, ao vivo.
   Logo depois do corte o vídeo inteiro encolhe pro quadro na parede, ao lado da cabeça dela, com moldura e sombra,
   enquanto ela fica na frente, do tamanho de sempre; aí, um de cada vez, um quadro igual encolhe dentro do quadro (3
   vezes), cada um com um toque de madeira. Perto do corte a câmera mergulha no quadro, acelerando: o quadro cresce até a
   tela inteira e ela passa pela câmera, mais rápido que o quadro (como quem está mais perto), e sai; o quadro enche a
   tela um quadro antes do corte. O quadro nunca passa na frente dela: o lugar dele sai do contorno dela no quadro todo.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), a sala sem ela ("sala": a parede atrás), o vídeo
   dela ("original": o que vira o quadro) e ela recortada ("voce": ela na frente); e os dados do quadro: p._contorno (o
   contorno de cima dela, pra achar a parede livre do lado da cabeça) e p._rosto (quando falta o contorno). Os quadros
   de dentro saem do mesmo vídeo por um filtro (a mesma imagem, encolhida no lugar certo): todos no mesmo instante.
   Sons: encolhe, quadro e mergulho (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro).
   params: cor (a moldura), sons. Só tweens na `tl` (tl.set quadro a quadro, um por elemento e por quadro).
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var LADOS = [91, 904];        // px: a área segura dos lados (o quadro fica inteiro dentro dela)
  var TOPO = 250;               // px: o alto do quadro na parede (logo abaixo da área segura de cima, 230)
  var TAMANHO = [0.22, 0.4];    // a largura do quadro em vezes a tela: a menor e a maior (vale a maior que cabe sem encostar nela)
  var FOLGA = 28;               // px: o quadro fica pelo menos isso longe dela (do contorno de cima dela, no quadro todo)
  var NIVEIS = 4;               // quantos quadros: o da parede e mais 3, um dentro do outro
  var LINHA = [6, 4.2, 3, 2.2]; // px na tela: a moldura de cada quadro (a de fora mais grossa)
  var SOMBRA = [20, 46, 0.34];  // a sombra de cada quadro na parede, em px do quadro de fora (desce, espalha) e a força
  var MACIO = 0.45;             // o desfoque que tira o serrilhado das imagens encolhidas (px da imagem, por vez encolhida)
  // os tempos (s), num quadro de REF segundos; num quadro mais curto tudo encolhe junto
  var ENCOLHE = [0.08, 0.46];   // o vídeo encolhe pro quadro na parede: quando começa e quanto leva (rápido, assentando)
  var DENTRO = [0.42, 0.3];     // o 1º quadro de dentro começa a encolher, e o passo até o próximo
  var DENTRO_DUR = [0.28, 0.24, 0.2];   // quanto cada quadro de dentro leva encolhendo
  var MERGULHO = 0.62;          // o mergulho no quadro, acelerando (enche a tela um quadro antes do corte)
  var PASSA = [1.0, 1.22, 1.5, 1.85, 2.2, 2.8, 3.6, 4.6, 5.8];   // ela passando pela câmera nos últimos quadros do mergulho:
                                // o tamanho dela, quadro a quadro (no último ela já saiu)
  var REF = 3.0;
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos: a mesma conta pro movimento e pros sons (só pela duração do quadro, então a prévia e o vídeo batem)
  function tempos(duracao) {
    var k = Math.max(0.05, Math.min(1, duracao / REF)), fim = Math.max(2 * QD, duracao - QD), dentro = [];
    for (var i = 0; i < NIVEIS - 1; i++) dentro.push({de: (DENTRO[0] + i * DENTRO[1]) * k, dur: DENTRO_DUR[Math.min(i, DENTRO_DUR.length - 1)] * k});
    var ult = dentro.length ? dentro[dentro.length - 1] : {de: 0, dur: 0};
    return {k: k, fim: fim, e0: ENCOLHE[0] * k, e1: ENCOLHE[1] * k, dentro: dentro,
            mg: Math.min(fim - 3 * QD, Math.max(ult.de + ult.dur, fim - MERGULHO * k))};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["moldura-infinita"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio + T.e0, "encolhe.wav"]];
    T.dentro.forEach(function (d) { s.push([inicio + d.de + d.dur * 0.55, "quadro.wav"]); });
    s.push([inicio + T.mg, "mergulho.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function sai(u, f) { u = Math.max(0, Math.min(1, u)); return f === "expo" ? (u >= 1 ? 1 : 1 - Math.pow(2, -10 * u)) : 1 - Math.pow(1 - u, 4); }

window.EFEITOS["moldura-infinita"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  var T = tempos(duracao), nq = Math.round(duracao * 30), cor = hex(p.cor, "#FFFFFF");

  // ---- o lugar do quadro: o lado da cabeça com mais parede livre, do maior tamanho que cabe sem encostar nela
  var CH = (p._contorno || []).filter(function (c) { return c && c[1] && c[1].length; }), alto = [];
  if (CH.length) {
    for (var j = 0; j < CH[0][1].length; j++) alto.push(Math.min.apply(null, CH.map(function (c) { return c[1][j] * H; })));
  } else {             // sem contorno: o rosto dela (do topo da cabeça pra baixo, com o cabelo) faz as vezes dele
    var R = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
    for (var j = 0; j < 54; j++) {
      var xm = (j + 0.5) * W / 54, y = H;
      R.forEach(function (r) { if (Math.abs(xm - r[1] * W) < r[3] * W * 1.5) y = Math.min(y, (r[2] - r[4]) * H); });
      alto.push(y);
    }
  }
  function invade(x0, w) {       // o quanto o quadro (com a folga) entra nela: 0 = livre
    var fundo = TOPO + w * H / W + FOLGA, FX = W / alto.length, pior = 0;
    for (var j = 0; j < alto.length; j++) {
      if ((j + 1) * FX < x0 - FOLGA || j * FX > x0 + w + FOLGA) continue;
      pior = Math.max(pior, fundo - alto[j]);
    }
    return pior;
  }
  var lado = null;
  [0, 1].forEach(function (sd) {
    for (var w = Math.round(TAMANHO[1] * W); w >= TAMANHO[0] * W; w -= 4) {
      var x0 = sd ? LADOS[1] - w : LADOS[0];
      if (invade(x0, w) <= 0) { if (!lado || w > lado.w) lado = {x0: x0, w: w}; return; }
    }
  });
  if (!lado) {                   // não cabe livre nem pequeno: o menor, do lado em que entra menos nela (ela fica na frente)
    var w0 = Math.round(TAMANHO[0] * W), a = invade(LADOS[0], w0), b = invade(LADOS[1] - w0, w0);
    lado = {x0: a <= b ? LADOS[0] : LADOS[1] - w0, w: w0};
  }
  var S = lado.w / W, CX = lado.x0 / (1 - S), CY = TOPO / (1 - S);   // cada quadro é S do de fora, em volta de (CX, CY)
  var ORIGEM = CX.toFixed(2) + "px " + CY.toFixed(2) + "px";

  // ---- o estado de cada quadro no tempo t (s do quadro): s1 = o quadro da parede na tela; sg[k] = o quadro k dentro dele
  function estado(t) {
    t = Math.min(t, T.fim);
    var s1 = 1, ez = 0;
    if (t >= T.mg) { ez = Math.pow((t - T.mg) / Math.max(QD, T.fim - T.mg), 2); s1 = S * Math.pow(1 / S, ez); }
    else if (t >= T.e0) s1 = 1 + (S - 1) * sai((t - T.e0) / T.e1, "expo");
    var sg = [1], vez = [1];      // vez = o quanto cada um já encolheu dentro do de fora (0 a 1)
    T.dentro.forEach(function (d, i) {   // antes da vez dele, igual ao de fora (a mesma imagem: não se vê)
      var u = t < d.de ? 0 : sai((t - d.de) / d.dur);
      sg.push(sg[i] * (1 + (S - 1) * u));
      vez.push(u);
    });
    return {s1: s1, ez: ez, sg: sg, vez: vez};
  }

  // ---- as folhas: a parede (a sala sem ela) > o quadro da parede (sombras, o vídeo com os quadros de dentro) > as molduras > ela
  if (sala) sala.style.cssText = CHEIA + "object-fit:cover;";
  var g1 = doc.createElement("div");
  g1.style.cssText = CHEIA + "transform-origin:" + ORIGEM + ";will-change:transform;";
  el.appendChild(g1);
  function sombra(i) {           // a sombra de cada quadro na parede (só a sombra: o meio é vazio), do tamanho do quadro
    var d = doc.createElement("div");
    d.style.cssText = CHEIA + "transform-origin:" + ORIGEM + ";opacity:0;box-shadow:0 " + (SOMBRA[0] / S).toFixed(1) + "px " +
      (SOMBRA[1] / S).toFixed(1) + "px rgba(0,0,0," + SOMBRA[2] + ");";
    g1.appendChild(d);
    return d;
  }
  var sombras = [sombra(0)];

  // o filtro: cada quadro de dentro é o próprio vídeo encolhido (um mapa de deslocamento em volta do mesmo ponto)
  var id = "moldura-infinita-" + Math.round(inicio * 1000), svg = doc.createElementNS(NS, "svg");
  svg.setAttribute("width", "0"); svg.setAttribute("height", "0"); svg.style.cssText = "position:absolute;left:0;top:0";
  function no(pai, tag, at) {
    var n = doc.createElementNS(NS, tag);
    for (var a in at) n.setAttribute(a, at[a]);
    pai.appendChild(n);
    return n;
  }
  var cv = doc.createElement("canvas"); cv.width = 256; cv.height = 256;
  var cx = cv.getContext("2d"), im = cx.createImageData(256, 256);
  for (var y = 0; y < 256; y++) for (var x = 0; x < 256; x++) {   // vermelho = de um lado ao outro, verde = de cima a baixo
    var o = 4 * (y * 256 + x);
    im.data[o] = Math.round(255 * (0.5 + ((x + 0.5) / 256 - 0.5) * W / H));
    im.data[o + 1] = Math.round(255 * (y + 0.5) / 256);
    im.data[o + 2] = 0; im.data[o + 3] = 255;
  }
  cx.putImageData(im, 0, 0);
  var mapa = cv.toDataURL("image/png");
  var f = no(no(svg, "defs", {}), "filter", {id: id, filterUnits: "userSpaceOnUse", primitiveUnits: "userSpaceOnUse", x: 0, y: 0,
                                            width: W, height: H, "color-interpolation-filters": "sRGB"});
  var passos = [];
  for (var k = 1; k < NIVEIS; k++) {
    var pz = {};
    pz.blur = no(f, "feGaussianBlur", {"in": "SourceGraphic", stdDeviation: 0, edgeMode: "duplicate", result: "m" + k});
    pz.off = no(f, "feOffset", {"in": "m" + k, dx: 0, dy: 0, result: "o" + k});
    pz.img = no(f, "feImage", {x: 0, y: 0, width: W, height: H, preserveAspectRatio: "none", result: "p" + k});
    pz.img.setAttribute("href", mapa);
    pz.img.setAttributeNS("http://www.w3.org/1999/xlink", "xlink:href", mapa);
    pz.mov = no(f, "feDisplacementMap", {"in": "o" + k, in2: "p" + k, scale: 0, xChannelSelector: "R", yChannelSelector: "G",
                                          x: 0, y: 0, width: W, height: H, result: "q" + k});
    passos.push(pz);
  }
  var junta = no(f, "feMerge", {});
  no(junta, "feMergeNode", {"in": "SourceGraphic"});
  passos.forEach(function (pz, i) { no(junta, "feMergeNode", {"in": "q" + (i + 1)}); });
  el.appendChild(svg);
  var filt = doc.createElement("div");
  filt.style.cssText = CHEIA + "filter:url(#" + id + ");";
  g1.appendChild(filt);
  orig.style.cssText = CHEIA + "object-fit:cover;";
  filt.appendChild(orig);
  for (var k = 1; k < NIVEIS; k++) sombras.push(sombra(k));

  // as molduras, desenhadas na tela (a espessura fica certa em todo tamanho)
  var linhas = doc.createElementNS(NS, "svg");
  linhas.setAttribute("width", W); linhas.setAttribute("height", H); linhas.setAttribute("viewBox", "0 0 " + W + " " + H);
  linhas.style.cssText = CHEIA + "overflow:visible;";
  var molduras = [];
  for (var k = 0; k < NIVEIS; k++) molduras.push(no(linhas, "rect", {x: 0, y: 0, width: W, height: H, fill: "none", stroke: cor, "stroke-width": 0, opacity: 0}));
  el.appendChild(linhas);

  // ela na frente, do tamanho de sempre; no fim do mergulho passa pela câmera, em volta do mesmo ponto
  if (voce) { voce.style.cssText = CHEIA + "object-fit:cover;transform-origin:" + ORIGEM + ";opacity:0;"; el.appendChild(voce); }

  // ---- quadro a quadro (só o que muda)
  var antes = {};
  function poe(chave, alvo, v, q) {
    var js = JSON.stringify(v);
    if (antes[chave] === js) return;
    if (antes[chave] === undefined) tl.fromTo(alvo, v, Object.assign({duration: QD, ease: "none", immediateRender: true}, v), inicio + q / 30);
    else tl.set(alvo, v, inicio + q / 30);
    antes[chave] = js;
  }
  var qmg = Math.round(T.mg * 30), qfim = Math.round(T.fim * 30), qpassa = Math.max(qmg, qfim - PASSA.length + 1);
  function r1(v) { return +v.toFixed(2); }
  for (var q = 0; q <= nq; q++) {
    var t = q / 30, E = estado(t), on = t >= T.e0 - 1e-6;
    poe("g1", g1, {scale: +E.s1.toFixed(5)}, q);
    sombras.forEach(function (d, i) {
      var vis = i === 0 ? (on ? Math.min(1, (1 - E.s1) / (1 - S)) : 0) : E.vez[i];   // a sombra chega junto com o encolher
      poe("s" + i, d, {scale: +E.sg[i].toFixed(5), opacity: +vis.toFixed(3)}, q);
    });
    passos.forEach(function (pz, i) {
      var sg = E.sg[i + 1], rx = CX * (1 - sg), ry = CY * (1 - sg), rw = W * sg, rh = H * sg;
      var caixa = {x: r1(rx), y: r1(ry), width: r1(rw), height: r1(rh)};
      poe("b" + i, pz.blur, {attr: {stdDeviation: +(MACIO * (1 / sg - 1)).toFixed(2)}}, q);
      poe("o" + i, pz.off, {attr: {dx: r1((CX - W / 2) * (1 - sg)), dy: r1((CY - H / 2) * (1 - sg))}}, q);
      poe("i" + i, pz.img, {attr: caixa}, q);
      poe("m" + i, pz.mov, {attr: Object.assign({scale: r1(H * (1 - sg))}, caixa)}, q);
    });
    molduras.forEach(function (m, i) {
      var g = E.s1 * E.sg[i], lw = i === 0 ? LINHA[0] * (1 - E.ez) : LINHA[i] + (LINHA[i - 1] - LINHA[i]) * E.ez;
      var vis = i === 0 ? on : t >= T.dentro[i - 1].de - 1e-6;
      poe("l" + i, m, {attr: {x: r1(CX * (1 - g) + lw / 2), y: r1(CY * (1 - g) + lw / 2), width: r1(Math.max(0, W * g - lw)),
                              height: r1(Math.max(0, H * g - lw)), "stroke-width": r1(lw), opacity: vis && lw > 0.05 ? 1 : 0}}, q);
    });
    if (voce) poe("v", voce, {scale: q >= qpassa ? PASSA[Math.min(PASSA.length - 1, q - qpassa)] : 1,
                              opacity: on && q < qfim ? 1 : 0}, q);
  }
};
})();
