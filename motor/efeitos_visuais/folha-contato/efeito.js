/* Folha de contato (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Logo
   depois do corte o vídeo dela encolhe pra primeira foto de uma folha de contato (6 x 5 fotos, como as de filme), num
   fundo escuro; as outras fotos assentam de dentro pra fora, numeradas, e em cima da folha a fala dela sobe palavra por
   palavra, na hora em que ela fala (uma linha nova empurra a anterior pra cima). Aí a folha revela uma foto por vez,
   devagar no começo e cada vez mais rápido, cada uma com um flash: as reveladas ficam em preto e branco e a da vez, com o
   quadradinho na cor de destaque, fica colorida. Na última, ela mesma, ao vivo, toma a foto e a folha mergulha nela até
   a tela inteira, um quadro antes do corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original": o que encolhe e o que
   volta no mergulho), a sala sem ela ("sala") e ela recortada ("voce"): as duas juntas são a foto que se repete na folha
   (todas no mesmo instante: o motor só dá os vídeos do próprio quadro). E os dados do quadro: p._palavras (a fala com os
   tempos), p._legenda (a fonte da legenda, se faltar a do campo) e p._rosto (cada foto enquadra o rosto dela). Sons: encolhe,
   obturador e mergulho (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro).
   params: texto (a frase em cima da folha; vazia = a fala do quadro, palavra por palavra na hora em que ela fala), fonte
   (o motor manda _familia e _peso), fundo, cor (as letras), destaque (o quadradinho da foto da vez; de fábrica, o
   destaque do vídeo), sons. Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var COLS = 6, LINS = 5;        // a folha: 6 fotos por linha, 5 linhas
  var FOTO = {larg: 128, alt: 171};   // px: cada foto (3:4), do tamanho que a folha cabe na área segura
  var VAO = 9;                   // px entre as fotos
  var MEIO_X = 497;              // px: o centro da folha e da frase (o meio da área segura dos lados: de 91 a 904)
  var TOPO = 0.12, BASE = 0.892; // fração da tela: a área segura de cima e a de baixo (a folha e a frase ficam no meio delas)
  var FRASE = {alt: 132, letra: 104, larg: 800, vao: 34};   // px: a faixa da frase, a letra maior, a largura e o vão até a folha
  var LETRAS = 14;               // letras por linha da frase, no máximo (a linha diminui pra caber na largura)
  var MAIUSCULAS = true;         // a frase sai em maiúsculas
  var ROSTO_ALTURA = 0.37;       // o centro do rosto dela fica a essa fração do alto de cada foto
  var CINZA = 0;                 // a cor das fotos reveladas (0 = preto e branco; 1 = colorida)
  var CONTRASTE = 1.12;          // o contraste das fotos em preto e branco
  var FLASH = [0.4, 0.2];        // o flash de cada foto revelada: o brilho e quanto leva pra sumir (s)
  var ACELERA = 1.7;             // as fotos revelam devagar no começo e cada vez mais rápido (1 = sempre no mesmo ritmo)
  var ENCOLHE = 0.22;            // s depois do corte: o vídeo começa a encolher pra 1ª foto
  var ENCOLHE_DUR = 0.3;         // s: o encolher (rápido no meio, macio nas pontas)
  var ASSENTA = [0.06, 0.025, 0.2];   // s: as outras fotos assentam: depois do encolher, a mais de cada passo pra fora, e quanto leva
  var SEGURA = 3 / 30;           // s: a última foto, colorida e com o quadradinho, antes do mergulho
  var MERGULHO = 0.3;            // s: a folha mergulha na última foto até a tela inteira (acaba um quadro antes do corte)
  var SOBE = 0.3, EMPURRA = 0.24;     // s: cada palavra subindo, e a linha nova empurrando a anterior
  var CLIQUE = 0.12;             // s: o mínimo entre dois cliques do obturador
  var REF = 3.0;                 // s: o quadro em que os tempos acima valem; num quadro mais curto tudo encolhe junto
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  var S = FOTO.larg / W, CORTE = FOTO.alt / S;              // a escala do vídeo numa foto, e a altura do vídeo que cabe nela
  var GL = COLS * FOTO.larg + (COLS - 1) * VAO, GA = LINS * FOTO.alt + (LINS - 1) * VAO;
  var BLOCO = FRASE.alt + FRASE.vao + GA, Y_FRASE = Math.round(TOPO * H + ((BASE - TOPO) * H - BLOCO) / 2);
  var X0 = Math.round(MEIO_X - GL / 2), Y0 = Y_FRASE + FRASE.alt + FRASE.vao;
  function cx(i) { return X0 + (i % COLS) * (FOTO.larg + VAO); }
  function cy(i) { return Y0 + Math.floor(i / COLS) * (FOTO.alt + VAO); }
  var N = COLS * LINS;

  // os tempos (s do quadro): a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.min(1, duracao / REF), fim = duracao - QD;
    var e0 = ENCOLHE * k, e1 = e0 + ENCOLHE_DUR * k;
    var mais = 0; for (var i = 0; i < N; i++) mais = Math.max(mais, Math.hypot(i % COLS, Math.floor(i / COLS)));
    var mg = fim - MERGULHO * k, ult = mg - SEGURA;
    var r0 = Math.min(e1 + (ASSENTA[0] + mais * ASSENTA[1] + ASSENTA[2]) * k, ult - 3 * QD);
    // as fotos: em quadros inteiros, devagar no começo e cada vez mais rápido; mais fotos que quadros, várias juntas
    var F0 = Math.round(r0 * 30), FL = Math.max(F0, Math.round(ult * 30)), NF = FL - F0, f = [];
    for (i = 0; i < N; i++) f.push(F0 + Math.round(NF * (1 - Math.pow(1 - i / (N - 1), ACELERA))));
    if (NF >= N - 1) {
      for (i = 1; i < N; i++) f[i] = Math.max(f[i], f[i - 1] + 1);
      for (i = N - 2; i >= 0; i--) f[i] = Math.min(f[i], f[i + 1] - 1);
    }
    return {k: k, e0: e0, e1: e1, r0: F0 / 30, foto: f.map(function (x) { return x / 30; }), mg: FL / 30 + SEGURA, fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["folha-contato"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio + T.e0, "encolhe.wav"]], antes = -1;
    T.foto.forEach(function (t) { if (t - antes >= CLIQUE) { s.push([inicio + t, "obturador.wav"]); antes = t; } });
    s.push([inicio + Math.max(0, T.mg - 0.05), "mergulho.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function sem(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9%$&]/g, ""); }
  function mediana(v) { v = v.slice().sort(function (a, b) { return a - b; }); return v[v.length >> 1]; }

window.EFEITOS["folha-contato"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  var T = tempos(duracao), k = T.k, at = function (t) { return inicio + t; };
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  var L = p._legenda || {};
  var fundo = hex(p.fundo, "#141414"), cor = hex(p.cor, "#FFFFFF"), dest = hex(p.destaque, "#FFFFFF");
  var fam = '"' + (p._familia || L.familia || "sans-serif") + '", sans-serif', peso = p._peso || L.peso || 800;
  function mix(a, pct, b) { return "color-mix(in srgb, " + a + " " + pct + "%, " + (b || "transparent") + ")"; }
  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var n in a) e.setAttribute(n, a[n]); pai.appendChild(e); return e; }

  // cada foto enquadra o rosto dela (o mesmo recorte o quadro todo, pelo rosto do meio do quadro)
  var R = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  var rostoY = R.length ? mediana(R.map(function (x) { return x[2] * H; })) : 0.4 * H;
  var cima = Math.max(0, Math.min(H - CORTE, rostoY - ROSTO_ALTURA * CORTE)), baixo = H - cima - CORTE;
  var CLIP0 = "inset(0px 0px 0px 0px)", CLIP1 = "inset(" + cima.toFixed(1) + "px 0px " + baixo.toFixed(1) + "px 0px)";

  // a pilha: o fundo escuro > a folha (as fotos repetidas, as capas numeradas, os flashes, o quadradinho, o vídeo dela, a frase)
  var bg = div(el, CHEIA + "background:" + fundo + ";opacity:0");
  var folha = div(el, CHEIA + "transform-origin:0 0");

  // as fotos: a sala e ela recortada numa foto (a 1ª), repetida pela folha inteira por um filtro; as reveladas em preto e
  // branco, a da vez colorida
  var id = "folha-contato-" + Math.round(inicio * 1000);
  var svg = no(folha, "svg", {width: 0, height: 0}); svg.style.cssText = "position:absolute;left:0;top:0";
  var f = no(no(svg, "defs", {}), "filter", {id: id, filterUnits: "userSpaceOnUse", primitiveUnits: "userSpaceOnUse", x: 0, y: 0, width: W, height: H,
                                            "color-interpolation-filters": "sRGB"});
  no(f, "feOffset", {"in": "SourceGraphic", dx: 0, dy: 0, x: X0, y: Y0, width: FOTO.larg + VAO, height: FOTO.alt + VAO, result: "uma"});
  no(f, "feTile", {"in": "uma", x: X0, y: Y0, width: GL, height: GA, result: "todas"});
  no(f, "feColorMatrix", {"in": "todas", type: "saturate", values: CINZA, result: "pb"});
  var ct = no(f, "feComponentTransfer", {"in": "pb", result: "pb2"});
  ["feFuncR", "feFuncG", "feFuncB"].forEach(function (fn) { no(ct, fn, {type: "linear", slope: CONTRASTE, intercept: (0.5 - 0.5 * CONTRASTE).toFixed(3)}); });
  var daVez = no(f, "feOffset", {"in": "todas", dx: 0, dy: 0, x: cx(0), y: cy(0), width: FOTO.larg, height: FOTO.alt, result: "cor"});
  var junta = no(f, "feMerge", {}); no(junta, "feMergeNode", {"in": "pb2"}); no(junta, "feMergeNode", {"in": "cor"});
  var grade = div(folha, CHEIA + "filter:url(#" + id + ");opacity:0");
  var uma = div(grade, "position:absolute;left:" + X0 + "px;top:" + Y0 + "px;width:" + FOTO.larg + "px;height:" + FOTO.alt + "px;overflow:hidden;background:" + fundo);
  var dentro = div(uma, CHEIA + "transform-origin:0 0;transform:translate(0px," + (-cima * S).toFixed(2) + "px) scale(" + S.toFixed(5) + ")");
  [sala, voce].forEach(function (v) { if (v) { v.style.cssText = CHEIA + "object-fit:cover;"; dentro.appendChild(v); } });
  if (!sala && !voce) uma.style.background = mix(cor, 8, fundo);

  // as capas (a foto ainda não revelada: o número no meio), o flash e a etiqueta com o número (depois de revelada)
  function num(i) { return (i < 9 ? "0" : "") + (i + 1); }
  var letraN = "font-family:" + fam + ";font-weight:600;font-variant-numeric:tabular-nums;letter-spacing:.03em;";
  var capas = [], flashes = [], tabs = [];
  for (var i = 0; i < N; i++) {
    var c = div(folha, "position:absolute;left:" + cx(i) + "px;top:" + cy(i) + "px;width:" + FOTO.larg + "px;height:" + FOTO.alt + "px;opacity:0;" +
                       "background:" + mix(cor, 7, fundo) + ";box-shadow:inset 0 0 0 1.5px " + mix(cor, 13) + ";" + letraN +
                       "font-size:30px;line-height:" + FOTO.alt + "px;text-align:center;color:" + mix(cor, 34));
    c.textContent = num(i);
    capas.push(c);
    flashes.push(div(folha, "position:absolute;left:" + cx(i) + "px;top:" + cy(i) + "px;width:" + FOTO.larg + "px;height:" + FOTO.alt + "px;opacity:0;background:" + cor));
    var tb = div(folha, "position:absolute;left:" + cx(i) + "px;top:" + (cy(i) + FOTO.alt - 21) + "px;padding:0 6px;height:21px;opacity:0;background:" + fundo + ";" +
                        letraN + "font-size:14px;line-height:21px;color:" + cor);
    tb.textContent = num(i);
    tabs.push(tb);
  }
  var cursor = div(folha, "position:absolute;left:" + (cx(0) - 5) + "px;top:" + (cy(0) - 5) + "px;width:" + (FOTO.larg + 10) + "px;height:" + (FOTO.alt + 10) +
                          "px;box-sizing:border-box;border:4px solid " + dest + ";box-shadow:0 0 14px " + mix(dest, 55) + ";opacity:0");

  // o vídeo dela: encolhe pra 1ª foto e, no fim, toma a última
  orig.style.cssText = CHEIA + "object-fit:cover;transform-origin:0 0";
  folha.appendChild(orig);

  // a frase: a fala do quadro (ou o que ela escreveu), em linhas que se empurram, cada palavra subindo na hora dela
  var falas = (p._palavras || []).filter(function (w) { return w && String(w[0] || "").trim(); });
  var escrito = String(p.texto || "").replace(/\s+/g, " ").trim(), ws;
  var t0 = T.e1, t1 = Math.max(t0 + 0.1, T.mg - 0.15);
  if (escrito) {
    var pal = escrito.split(" ");
    ws = pal.map(function (w, j) { return [w, t0 + (t1 - t0) * j / Math.max(1, pal.length)]; });
  } else ws = falas.map(function (w) { return [String(w[0]).trim(), +w[1]]; });
  // quem falou antes da folha sobe logo, uma atrás da outra; quem fala depois do mergulho se aperta antes dele
  ws.forEach(function (w, j) { w[1] = Math.max(w[1], t0 + 0.06 * j * k); });
  for (var j = ws.length - 1; j >= 0; j--) ws[j][1] = Math.min(ws[j][1], t1 - 0.05 * (ws.length - 1 - j) * k);
  for (j = 1; j < ws.length; j++) ws[j][1] = Math.max(ws[j][1], ws[j - 1][1]);
  ws.forEach(function (w) { w[1] = Math.max(t0, w[1]); });
  var lig = {}, LN = [], cur = [];
  (p._ligacao || []).forEach(function (w) { lig[sem(w)] = 1; });
  ws.forEach(function (w) {
    if (cur.length && cur.concat([w]).map(function (x) { return x[0]; }).join(" ").length > LETRAS) { LN.push(cur); cur = []; }
    cur.push(w);
  });
  if (cur.length) LN.push(cur);
  for (j = 0; j < LN.length - 1; j++)        // uma palavra de ligação nunca termina uma linha (vai pra seguinte, se couber)
    while (LN[j].length > 1 && lig[sem(LN[j][LN[j].length - 1][0])] &&
           (LN[j][LN[j].length - 1][0] + " " + LN[j + 1].map(function (x) { return x[0]; }).join(" ")).length <= LETRAS + 4)
      LN[j + 1].unshift(LN[j].pop());
  var faixa = div(folha, "position:absolute;left:" + (MEIO_X - FRASE.larg / 2 - 60) + "px;top:" + Y_FRASE + "px;width:" + (FRASE.larg + 120) + "px;height:" +
                         FRASE.alt + "px;overflow:hidden");
  var cv = doc.createElement("canvas"), cx2 = cv.getContext("2d"), linhaSpans = [];
  LN.forEach(function (ln, li) {
    var txt = ln.map(function (w) { return MAIUSCULAS ? w[0].toUpperCase() : w[0]; });
    var linha = div(faixa, "position:absolute;left:0;top:0;width:100%;height:" + FRASE.alt + "px;text-align:center;white-space:nowrap;font-family:" + fam +
                           ";font-weight:" + peso + ";font-size:" + FRASE.letra + "px;line-height:" + FRASE.alt + "px;letter-spacing:-.02em;color:" + cor +
                           ";transform-origin:50% 50%");
    var spans = txt.map(function (w, n) {
      if (n) linha.appendChild(doc.createTextNode(" "));
      var s = doc.createElement("span"); s.style.cssText = "display:inline-block"; s.textContent = w; linha.appendChild(s); return s;
    });
    // a linha cabe na largura: medida quando ela entra (a fonte já carregou)
    tl.set(linha, {scale: function () {
      cx2.font = peso + " " + FRASE.letra + "px " + fam;
      var m = cx2.measureText(txt.join(" ")).width || FRASE.letra * 0.6 * txt.join(" ").length;
      return Math.min(1, FRASE.larg / m);
    }}, at(Math.max(0, ln[0][1] - QD)));
    spans.forEach(function (s, n) {
      tl.fromTo(s, {yPercent: 110}, {yPercent: 0, duration: SOBE * k, ease: "expo.out", immediateRender: true}, at(ln[n][1]));
    });
    if (li) {   // a linha nova empurra a anterior pra cima, na 1ª palavra dela
      var ant = LN[li - 1], fora = ant.map(function (_, n) { return linhaSpans[li - 1][n]; });
      tl.fromTo(fora, {yPercent: 0}, {yPercent: -110, duration: EMPURRA * k, ease: "expo.out", immediateRender: false}, at(ln[0][1]));
    }
    linhaSpans.push(spans);
  });

  // 1) o encolher: o fundo escurece, o vídeo dela vira a 1ª foto, as outras capas assentam de dentro pra fora
  tl.fromTo(bg, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.e0));
  tl.fromTo(orig, {x: 0, y: 0, scale: 1, clipPath: CLIP0},
            {x: cx(0), y: cy(0) - cima * S, scale: S, clipPath: CLIP1, duration: ENCOLHE_DUR * k, ease: "expo.inOut", immediateRender: false}, at(T.e0));
  for (i = 0; i < N; i++) {
    var d = Math.hypot(i % COLS, Math.floor(i / COLS));
    tl.fromTo(capas[i], {opacity: 0, scale: 0.86}, {opacity: 1, scale: 1, duration: ASSENTA[2] * k, ease: "power3.out", immediateRender: true},
              at(Math.min(T.e1 + (ASSENTA[0] + d * ASSENTA[1]) * k, T.foto[i] - ASSENTA[2] * k)));
  }

  // 2) as fotos revelam uma a uma: a capa sai, o flash, a etiqueta; o quadradinho e a cor andam com a foto da vez
  tl.fromTo(grade, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.r0));
  tl.set(orig, {opacity: 0}, at(T.r0));
  tl.fromTo(cursor, {opacity: 0, x: 0, y: 0}, {opacity: 1, x: 0, y: 0, duration: QD, ease: "none", immediateRender: false}, at(T.r0));
  var ultimo = {};
  for (i = 0; i < N; i++) {
    var t = T.foto[i];
    tl.set(capas[i], {opacity: 0}, at(t));
    tl.set(tabs[i], {opacity: 1}, at(t));
    tl.fromTo(flashes[i], {opacity: FLASH[0]}, {opacity: 0, duration: FLASH[1] * k, ease: "power2.out", immediateRender: false}, at(t));
    ultimo[Math.round(t * 30)] = i;       // várias fotos no mesmo quadro: o quadradinho fica na última delas
  }
  Object.keys(ultimo).map(Number).sort(function (a, b) { return a - b; }).forEach(function (q) {
    var i = ultimo[q], tq = q / 30;
    if (tq <= T.r0 + 1e-6) return;       // a 1ª já está no lugar
    tl.set(cursor, {x: cx(i) - cx(0), y: cy(i) - cy(0)}, at(tq));
    tl.set(daVez, {attr: {x: cx(i), y: cy(i)}}, at(tq));
  });

  // 3) o mergulho: ela, ao vivo, toma a última foto e a folha mergulha nela até a tela inteira, um quadro antes do corte
  var U = N - 1, Z = 1 / S;
  tl.set(orig, {opacity: 1, x: cx(U), y: cy(U) - cima * S}, at(T.mg));
  tl.set(cursor, {opacity: 0}, at(T.mg));
  tl.fromTo(folha, {x: 0, y: 0, scale: 1}, {x: -cx(U) * Z, y: cima - cy(U) * Z, scale: Z, duration: T.fim - T.mg, ease: "power2.in", immediateRender: false}, at(T.mg));
  tl.fromTo(orig, {clipPath: CLIP1}, {clipPath: CLIP0, duration: T.fim - T.mg, ease: "power2.in", immediateRender: false}, at(T.mg));
};
})();
