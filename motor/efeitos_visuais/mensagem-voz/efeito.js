/* Mensagem de voz (Amanda, 2026-12-05; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). A fala
   dela vira uma mensagem de voz: o balão abre no espaço livre acima da cabeça (sem espaço ali, embaixo do queixo), a onda
   é a voz dela de verdade naquele trecho e enche atrás da linha que corre no tempo real (cada barra pula quando a linha
   passa), o tempo conta, e a transcrição cresce palavra por palavra num balãozinho embaixo, na hora em que ela fala, na
   letra da legenda (a legenda de verdade some no quadro: catálogo -> "tapa_legenda"). Na bolinha da foto é ela mesma,
   falando ao vivo (o recorte dela do próprio quadro). Perto do corte um toque envia: o balão sobe e voa pro canto, e o
   aviso de enviado aparece um instante. Tudo sai um quadro antes do corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original"), ela recortada ("voce"),
   p._onda (a voz em barras), p._palavras (a fala com os tempos), p._legenda (a letra da legenda), p._contorno (o contorno
   de cima dela, pra achar o espaço acima da cabeça) e p._rosto (pro queixo e pra bolinha). Sons: abre, toque, voa e o
   aviso (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro, então a prévia e o vídeo batem).
   params: texto (o aviso no fim), fonte (o motor manda _familia e _peso), cor (o balão; a letra clara ou escura sai
   sozinha pela cor), destaque (a linha que corre e o botão de enviar), foto (opcional: a imagem que ela carregou, já
   reduzida pelo motor, no lugar dela na bolinha; o fundo da bolinha é branco), sons.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var COL = {x: 90, w: 900};    // px: a coluna da conversa (o balão e a bolinha na ponta da direita)
  var BALAO = {alt: 140, raio: 32, ponta: 8};   // px: a altura do balão, o canto e o canto de baixo da direita (a "ponta")
  var FOTO = 84, VAO_FOTO = 12; // px: a bolinha com ela e o vão até o balão
  var ROSTO_NA_FOTO = 0.78;     // fração da bolinha: a largura do rosto dela lá dentro
  var BOTAO = {play: 80, envia: 72, tempo: 86};  // px: o play, o botão de enviar e a caixa do tempo
  var BARRA = {larg: 7, passo: 12, max: 106, min: 8};   // px: as barras da onda
  var CONTRASTE = 1.6;          // a diferença entre a voz alta e a baixa nas barras (1 = como a voz veio; mais = mais desenho)
  var FRASE = {alt: 52, letra: 34, folga: 24, vao: 10};  // px: o balãozinho da transcrição (altura, letra, folga dos lados, vão até o balão)
  var TOPO = 0.12;              // fração da tela: a área segura do Instagram em cima
  var FOLGA_CABECA = 14;        // px entre a transcrição e o topo da cabeça
  var QUEIXO = [28, 1300];      // embaixo do queixo: px abaixo dele, e a linha que o balão não passa
  var MENOR = 0.62;             // o balão encolhe até isso pra caber acima da cabeça; menos que isso, embaixo do queixo
  var ENVIA = 0.55;             // s antes do corte: o toque que envia
  var VOA = [0.05, 0.11, 0.22]; // s depois do toque: o balão sobe, começa a voar, e quanto o voo dura
  var AVISO = 0.25;             // s depois do toque: o aviso de enviado
  var CURTO = 2.0;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.max(0.3, Math.min(1, duracao / CURTO)), fim = duracao - QD;
    var envia = Math.max(0.35 * duracao, duracao - ENVIA * k);
    return {k: k, t0: 0.1 * k, envia: envia, sobe: envia + VOA[0] * k, voa: envia + VOA[1] * k, voo: VOA[2] * k,
            aviso: Math.min(envia + AVISO * k, fim - 0.14 * k), fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["mensagem-voz"] = function (p, inicio, duracao) {
    var T = tempos(duracao);
    return [[inicio + 0.03, "abre.wav"], [inicio + T.envia, "toque.wav"], [inicio + T.voa + 0.03, "voa.wav"], [inicio + T.aviso, "aviso.wav"]];
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function clara(c) {         // a cor é clara? (pra letra e os ícones saírem escuros nela)
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2] > 0.35;
  }

window.EFEITOS["mensagem-voz"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  var T = tempos(duracao), at = function (t) { return inicio + t; };
  if (sala) sala.style.opacity = 0;
  orig.style.cssText = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;";

  // as cores: o balão (a letra clara ou escura pela cor dele) e o destaque
  var cor = hex(p.cor, "#FFFFFF"), dest = hex(p.destaque, "#9DBFA6");
  var tinta = clara(cor) ? "#1A1A1A" : "#F5F3EF", sobreDest = clara(dest) ? "#1A1A1A" : "#F5F3EF";
  var L = p._legenda || {}, fam = '"' + (p._familia || L.familia || "sans-serif") + '", sans-serif', peso = p._peso || L.peso || 600;
  function mix(a, pct) { return "color-mix(in srgb, " + a + " " + pct + "%, transparent)"; }

  // onde fica: o topo da cabeça na largura da coluna (o 5º menor ao longo do quadro: um quadro solto não mexe), medido
  // no recorte; o queixo, o mais baixo do mapa do rosto
  var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0; });
  var CH = (p._contorno || []).filter(function (c) { return c && c[1] && c[1].length; }), cab = null;
  if (CH.length) {
    var NB = CH[0][1].length, j0 = Math.floor(COL.x / (W / NB)), j1 = Math.min(NB - 1, Math.floor((COL.x + COL.w) / (W / NB)));
    var tops = CH.map(function (c) { return Math.min.apply(null, c[1].slice(j0, j1 + 1)) * H; }).sort(function (a, b) { return a - b; });
    cab = tops[Math.floor(0.05 * (tops.length - 1))];
  } else if (p._cabeca > 0) cab = p._cabeca * H;
  else if (rs.length) cab = Math.min.apply(null, rs.map(function (x) { return (x[2] - x[4]) * H; }));
  var queixo = rs.length ? Math.max.apply(null, rs.map(function (x) { return (x[2] + x[4]) * H; })) : null;
  var precisa = BALAO.alt + FRASE.vao + FRASE.alt, topo = TOPO * H, esc = 1;
  if (cab !== null) {
    var cima = (cab - FOLGA_CABECA - topo) / precisa, baixo = queixo !== null ? (QUEIXO[1] - queixo - QUEIXO[0]) / precisa : -1;
    if (cima >= 0.97) esc = 1;
    else if (baixo >= Math.max(MENOR, Math.min(cima, 0.97))) { topo = queixo + QUEIXO[0]; esc = Math.min(1, baixo); }
    else esc = Math.max(MENOR, Math.min(1, cima));
  }

  // as medidas do balão (iguais em todo vídeo; o encolher é um transform só, no fim)
  var bw = COL.w - FOTO - VAO_FOTO, ondaX = 24 + BOTAO.play + 22, enviaX = bw - 18 - BOTAO.envia, tempoR = enviaX - 14;
  var N = Math.max(8, Math.floor((tempoR - BOTAO.tempo - 12 - ondaX + (BARRA.passo - BARRA.larg)) / BARRA.passo));
  var ondaW = N * BARRA.passo - (BARRA.passo - BARRA.larg);

  // a onda: a voz dela de verdade entre o começo da linha e o toque (o maior nível de cada pedaço)
  var O = p._onda || {de: 0, ate: duracao, barras: []}, B = O.barras || [], dur = T.envia - T.t0;
  var alt = [];
  for (var i = 0; i < N; i++) {
    var a = T.t0 + i / N * dur, b = T.t0 + (i + 1) / N * dur, m = 0;
    if (B.length) {
      var ia = Math.floor((a - O.de) / (O.ate - O.de) * B.length), ib = Math.ceil((b - O.de) / (O.ate - O.de) * B.length);
      var nq = 0;
      for (var q = Math.max(0, ia); q < Math.min(B.length, Math.max(ia + 1, ib)); q++) { m += B[q]; nq++; }
      m = nq ? m / nq : 0;
    } else m = 0.3 + 0.5 * Math.abs(Math.sin(i * 1.7));
    alt.push(m);
  }
  var mx = Math.max.apply(null, alt.concat([1e-6]));
  alt = alt.map(function (v) { return Math.max(BARRA.min, Math.round(BARRA.min + (BARRA.max - BARRA.min) * Math.pow(v / mx, CONTRASTE))); });

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  function svg(pai, w, h, css) { var s = doc.createElementNS(NS, "svg"); s.setAttribute("width", w); s.setAttribute("height", h); s.setAttribute("viewBox", "0 0 " + w + " " + h); s.style.cssText = css || ""; pai.appendChild(s); return s; }
  function no(pai, tag, at) { var e = doc.createElementNS(NS, tag); for (var k in at) e.setAttribute(k, at[k]); pai.appendChild(e); return e; }

  var tudo = div(el, "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;transform-origin:" + (COL.x + COL.w / 2) + "px " + topo + "px;" +
                     "transform:scale(" + esc.toFixed(3) + ")");
  var fila = div(tudo, "position:absolute;left:" + COL.x + "px;top:" + topo + "px;width:" + COL.w + "px;height:" + BALAO.alt + "px;opacity:0;transform-origin:100% 50%");
  var abre = div(fila, "position:absolute;left:0;top:0;width:100%;height:100%;transform-origin:100% 100%");

  // a bolinha: ela mesma falando (o recorte dela do quadro, com o rosto no meio), num fundo branco; ou a foto que ela
  // carregou (campo "foto", opcional), cobrindo a bolinha inteira
  var foto = div(abre, "position:absolute;right:0;bottom:0;width:" + FOTO + "px;height:" + FOTO + "px;border-radius:50%;overflow:hidden;background:#FFFFFF" +
                       ";box-shadow:0 6px 16px rgba(0,0,0,.28)");
  var balao = div(abre, "position:absolute;left:0;top:0;width:" + bw + "px;height:" + BALAO.alt + "px;background:" + cor + ";border-radius:" + BALAO.raio +
                        "px;border-bottom-right-radius:" + BALAO.ponta + "px;box-shadow:0 14px 34px rgba(0,0,0,.26), 0 2px 6px rgba(0,0,0,.16), inset 0 0 0 1.5px " + mix(tinta, 16));
  if (p.foto) {
    var img = doc.createElement("img");
    img.src = p.foto;
    img.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover";
    foto.appendChild(img);
    if (voce) voce.style.opacity = 0;
  } else if (voce && rs.length) {
    voce.style.cssText = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;object-fit:cover;transform-origin:0 0";
    foto.appendChild(voce);
    var antes = "";
    for (var f = 0; f * QD < duracao; f += 2) {           // a bolinha segue o rosto dela (o mapa do rosto, a cada 2 quadros)
      var t = f * QD, r = rs[0];
      for (var n = 0; n < rs.length && rs[n][0] <= t; n++) r = rs[n];
      var s = ROSTO_NA_FOTO * FOTO / (2 * r[3] * W), tx = FOTO / 2 - r[1] * W * s, ty = FOTO / 2 - (r[2] - 0.1 * r[4]) * H * s;
      var v = "translate(" + tx.toFixed(1) + "px," + ty.toFixed(1) + "px) scale(" + s.toFixed(4) + ")";
      if (v !== antes) { if (f === 0) voce.style.transform = v; else tl.set(voce, {transform: v}, at(t)); antes = v; }
    }
  } else if (voce) voce.style.opacity = 0;

  // o play (vira pausa enquanto toca), a onda (a de fundo e a que já tocou), a linha que corre, o tempo, o enviar
  var pl = svg(balao, BOTAO.play, BOTAO.play, "position:absolute;left:24px;top:" + (BALAO.alt - BOTAO.play) / 2 + "px");
  no(pl, "circle", {cx: 40, cy: 40, r: 40, fill: tinta});
  var play = no(pl, "path", {d: "M32 24 L58 40 L32 56 Z", fill: cor, stroke: cor, "stroke-width": 4, "stroke-linejoin": "round"});
  var pausa = no(pl, "g", {fill: cor}); no(pausa, "rect", {x: 27, y: 25, width: 9, height: 30, rx: 3}); no(pausa, "rect", {x: 44, y: 25, width: 9, height: 30, rx: 3});
  pausa.style.opacity = 0;
  function barras(cls, ids) {
    var s = svg(balao, ondaW, BALAO.alt, "position:absolute;left:" + ondaX + "px;top:0;overflow:visible");
    return alt.map(function (h, i) {
      return no(s, "rect", {x: i * BARRA.passo, y: (BALAO.alt / 2 - h / 2).toFixed(1), width: BARRA.larg, height: h, rx: BARRA.larg / 2,
                            fill: cls ? tinta : mix(tinta, 36)});
    }).concat([s]);
  }
  barras(false);
  var tocadas = barras(true), tocou = tocadas.pop();
  var linha = div(balao, "position:absolute;left:" + (ondaX - 3) + "px;top:" + (BALAO.alt - BARRA.max - 12) / 2 + "px;width:5px;height:" + (BARRA.max + 12) +
                         "px;border-radius:3px;background:" + dest);
  var cxT = "position:absolute;left:" + (tempoR - BOTAO.tempo) + "px;top:" + (BALAO.alt - 44) / 2 + "px;width:" + BOTAO.tempo + "px;height:44px;text-align:right;" +
            "font-family:" + fam + ";font-weight:500;font-size:34px;line-height:44px;letter-spacing:-.02em;font-variant-numeric:tabular-nums;color:" + tinta + ";opacity:0";
  var seg = [];
  for (var k = 0; k <= Math.floor(dur); k++) { var d = div(balao, cxT); d.textContent = "0:" + (k < 10 ? "0" : "") + k; seg.push(d); }
  var bt = svg(balao, BOTAO.envia, BOTAO.envia, "position:absolute;left:" + enviaX + "px;top:" + (BALAO.alt - BOTAO.envia) / 2 + "px;transform-origin:50% 50%");
  no(bt, "circle", {cx: 36, cy: 36, r: 36, fill: dest});
  no(bt, "path", {d: "M36 53 V21 M23 34 L36 21 L49 34", fill: "none", stroke: sobreDest, "stroke-width": 6, "stroke-linecap": "round", "stroke-linejoin": "round"});
  var toque = div(tudo, "position:absolute;left:" + (COL.x + enviaX + BOTAO.envia / 2 - 46) + "px;top:" + (topo + BALAO.alt / 2 - 46) + "px;width:92px;height:92px;" +
                        "border-radius:50%;background:" + mix(tinta, 30) + ";box-shadow:0 0 0 2px " + mix(tinta, 70) + ";opacity:0");

  // a transcrição: cresce palavra por palavra, presa na ponta da direita do balão; frase longa mostra as últimas palavras
  var falas = (p._palavras || []).filter(function (w) { return w && w[1] < T.fim - 0.15 && String(w[0]).trim(); });
  var caixa = L.caixa === "maiusculas" ? "uppercase" : "none";     // legenda em maiúsculas: a transcrição também
  var fraseW = div(tudo, "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;opacity:0;filter:drop-shadow(0 8px 16px rgba(0,0,0,.28))");
  var frase = div(fraseW, "position:absolute;right:" + (W - COL.x - bw) + "px;top:" + (topo + BALAO.alt + FRASE.vao) + "px;max-width:" + bw + "px;height:" + FRASE.alt +
                          "px;box-sizing:border-box;padding:0 " + FRASE.folga + "px;display:flex;justify-content:flex-end;overflow:hidden;background:" + cor +
                          ";border-radius:" + FRASE.alt / 2 + "px;box-shadow:inset 0 0 0 1.5px " + mix(tinta, 16));
  // frase longa: as palavras mais antigas somem pela esquerda num degradê (nunca cortadas secas)
  var some = div(frase, "position:absolute;left:0;top:0;width:" + FRASE.folga + "px;height:100%;border-radius:" + FRASE.alt / 2 + "px 0 0 " + FRASE.alt / 2 +
                        "px;background:linear-gradient(to right, " + cor + " 25%, " + mix(cor, 0) + ")");
  var fila2 = div(frase, "display:flex;flex:none;gap:0.28em;white-space:nowrap;font-family:" + fam + ";font-weight:" + peso + ";font-size:" + FRASE.letra +
                         "px;line-height:" + FRASE.alt + "px;letter-spacing:-0.01em;color:" + tinta + ";text-transform:" + caixa);
  var ws = falas.map(function (w) { var s = doc.createElement("span"); s.textContent = String(w[0]).trim(); s.style.display = "none"; fila2.appendChild(s); return s; });
  var aviso = div(tudo, "position:absolute;right:" + (W - COL.x - bw) + "px;top:" + (topo + BALAO.alt - 44) + "px;height:44px;padding:0 18px 0 20px;display:flex;" +
                        "align-items:center;gap:10px;border-radius:22px;background:" + cor + ";box-shadow:inset 0 0 0 1.5px " + mix(tinta, 16) + ";transform-origin:100% 50%;" +
                        "white-space:nowrap;font-family:" + fam + ";font-weight:600;font-size:27px;line-height:44px;letter-spacing:-.01em;color:" + tinta + ";opacity:0");
  aviso.appendChild(doc.createTextNode(String(p.texto || "Enviado").trim() || "Enviado"));
  var ck = svg(aviso, 34, 20);
  ["M2 11 L8 17 L21 3", "M12 15 L14 17 L27 3"].forEach(function (d) {
    no(ck, "path", {d: d, fill: "none", stroke: dest, "stroke-width": 3.4, "stroke-linecap": "round", "stroke-linejoin": "round"});
  });

  // o movimento. O balão abre do canto da bolinha
  var kk = T.k;
  tl.fromTo(fila, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(0));
  tl.fromTo(abre, {scale: 0.6}, {scale: 1, duration: 0.2 * kk, ease: "back.out(1.6)", immediateRender: false}, at(0));
  tl.fromTo(seg[0], {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(0));
  // a onda toca no tempo real: enche atrás da linha, cada barra pula quando a linha passa, o tempo conta
  tl.fromTo(tocou, {clipPath: "inset(0px 100% 0px 0px)"}, {clipPath: "inset(0px 0% 0px 0px)", duration: dur, ease: "none", immediateRender: true}, at(T.t0));
  tl.fromTo(linha, {x: 0}, {x: ondaW, duration: dur, ease: "none", immediateRender: false}, at(T.t0));
  tl.fromTo(play, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, at(T.t0));
  tl.fromTo(pausa, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.t0));
  tl.to(play, {opacity: 1, duration: QD, ease: "none"}, at(T.envia));
  tl.to(pausa, {opacity: 0, duration: QD, ease: "none"}, at(T.envia));
  for (k = 1; k < seg.length; k++) {
    tl.set(seg[k - 1], {opacity: 0}, at(T.t0 + k));
    tl.set(seg[k], {opacity: 1}, at(T.t0 + k));
  }
  tocadas.forEach(function (r, i) {
    var ti = T.t0 + i / N * dur;
    tl.fromTo(r, {scaleY: 1, transformOrigin: "50% 50%"}, {scaleY: 1.2, duration: 0.05 * kk, ease: "power2.out", immediateRender: false}, at(ti));
    tl.to(r, {scaleY: 1, duration: 0.13 * kk, ease: "power2.inOut"}, at(ti + 0.05 * kk));
  });
  // a transcrição: cada palavra na hora em que ela fala
  if (ws.length) {
    var t1 = Math.max(T.t0, falas[0][1]);
    tl.fromTo(fraseW, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(t1));
    falas.forEach(function (w, i) {
      tl.set(ws[i], {display: "inline"}, at(Math.max(t1, w[1])));
      tl.fromTo(ws[i], {opacity: 0, y: 8}, {opacity: 1, y: 0, duration: 0.1, ease: "power2.out", immediateRender: false}, at(Math.max(t1, w[1])));
    });
  }
  // o envio: o toque, o botão aceita, o balão sobe e voa pro canto de cima da direita
  tl.fromTo(toque, {opacity: 0, scale: 1.7}, {opacity: 1, scale: 1, duration: 0.1 * kk, ease: "power2.out", immediateRender: false}, at(T.envia - 0.1 * kk));
  tl.to(toque, {scale: 0.84, duration: 0.05 * kk, ease: "power2.out"}, at(T.envia));
  tl.to(toque, {scale: 1.2, opacity: 0, duration: 0.1 * kk, ease: "power2.out"}, at(T.envia + 0.07 * kk));
  tl.fromTo(bt, {scale: 0.8}, {scale: 1, duration: 0.16 * kk, ease: "back.out(2)", immediateRender: false}, at(T.envia));
  tl.to(fila, {y: -16, scale: 1.02, duration: T.voa - T.sobe, ease: "power2.out"}, at(T.sobe));
  tl.to(fila, {x: 980, y: -420, scale: 0.52, duration: T.voo, ease: "power2.in"}, at(T.voa));
  tl.to(fila, {opacity: 0, duration: QD, ease: "none"}, at(T.voa + T.voo));
  // o aviso de enviado; ele e a transcrição saem um quadro antes do corte
  tl.fromTo(aviso, {opacity: 0, scale: 0.7}, {opacity: 1, scale: 1, duration: 0.16 * kk, ease: "back.out(1.8)", immediateRender: false}, at(T.aviso));
  tl.to([aviso, fraseW], {opacity: 0, duration: 0.08 * kk, ease: "power1.out"}, at(T.fim - 0.08 * kk));
};
})();
