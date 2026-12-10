/* Palavra desenhada (Amanda, 2026-12-04; camada "atras"; base: a lógica de um efeito do Reel kit, reescrita aqui). Uma
   folha de papel entra atrás dela no corte, e uma palavra é desenhada a lápis acima da cabeça: primeiro, se tiver, uma
   frase pequena escrita, depois duas linhas-guia riscadas de lado a lado, as letras contornadas uma a uma (duas passadas
   leves de grafite), a hachura na cor escolhida enchendo as letras e um sublinhado por último. O traço treme de leve a
   cada 3 quadros, como desenho à mão, até o corte.
   O lugar é o da camada "atras" (da área segura até o topo da cabeça dela, medido no recorte; em todo zoom): a palavra
   cabe na largura, com o pé logo acima da cabeça (sem espaço, desce atrás dela). O motor vaza o contorno dela no efeito.
   Sons: um risco por letra, a hachura e o sublinhado (risco.wav, hachura.wav, sublinha.wav nesta pasta; o motor põe no
   vídeo pelo EFEITOS_SONS, a página toca na prévia).
   params: texto (a palavra; vem com a palavra mais forte da fala), frase (opcional, pequena, acima), fonte (o motor
   manda _familia e _peso), cor (da hachura e do sublinhado), papel (a cor da folha). As letras são medidas quando o
   efeito começa, com a fonte já carregada. Só tweens na `tl`. Contrato: motor/efeitos_visuais/CONTRATO.md.
   O que se ajusta mora aqui no topo: */
(function () {
  var TAM_MAX = 300;        // px: o maior tamanho da palavra (palavra longa diminui pra caber na largura)
  var LARGURA = 0.94;       // da largura segura: a largura máxima da palavra
  var ALTURA = 0.74;        // a altura da letra (com as altas), em relação ao tamanho da fonte
  var FRASE = 0.27;         // o tamanho da frase pequena, em relação à palavra
  var GRAFITE = "#2E2B28";  // o lápis (o traço é sempre grafite; a cor escolhida vai na hachura e no sublinhado)
  var TRACO = 2.4, PASSADA = 0.55;   // px: a espessura do contorno; a força da segunda passada
  var HACHURA_PASSO = 6.5, HACHURA_TRACO = 3;   // px: a distância entre os riscos da hachura e a espessura deles
  var DENTE = 0.22;         // a força do dente do papel (a textura); 0 = folha lisa
  var TREME = 2.2;          // px: o quanto o traço treme a cada desenho (como à mão)
  var TEMPOS = {frase: [0.05, 0.45], guias: [0.30, 0.22], letra: 0.13, passo: 0.07, hachura: [0.15, 0.10], sublinha: [0.08, 0.22]};
                            // s (num quadro de 2,5 s ou mais; em quadro curto tudo encolhe junto): quando começa e quanto
                            // dura cada parte; letra = o contorno de uma letra, passo = a distância entre o começo de duas
  var W = 1080, H = 1920, NS = "http://www.w3.org/2000/svg", QD = 1 / 30;

  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto, e o sublinhado acaba antes do corte
  function tempos(p, inicio, duracao) {
    var n = Array.from(String(p.texto || "").trim()).length || 1, k = Math.min(1, duracao / 2.5);
    var t = function (x) { return x * k; };
    var fr = p.frase ? [inicio + t(TEMPOS.frase[0]), t(TEMPOS.frase[1])] : null;
    var g0 = inicio + (fr ? t(TEMPOS.frase[0] + TEMPOS.frase[1] * 0.6) : t(0.05));
    var gu = [g0, t(TEMPOS.guias[1])], l0 = g0 + t(TEMPOS.guias[0]);
    var letras = [];
    for (var j = 0; j < n; j++) letras.push(l0 + j * t(TEMPOS.passo));
    var lfim = letras[n - 1] + t(TEMPOS.letra);
    var ha = [letras[0] + t(TEMPOS.hachura[0]), lfim + t(TEMPOS.hachura[1])];
    var su = [lfim + t(TEMPOS.sublinha[0]), t(TEMPOS.sublinha[1])];
    var sobra = inicio + duracao - QD - (su[0] + su[1]);
    if (sobra < 0) {          // quadro curto: tudo encolhe mais, na mesma proporção, a partir do começo
      var e = (duracao - QD) / (su[0] + su[1] - inicio);
      var c = function (x) { return inicio + (x - inicio) * e; };
      if (fr) fr = [c(fr[0]), fr[1] * e];
      gu = [c(gu[0]), gu[1] * e]; letras = letras.map(c); ha = [c(ha[0]), c(ha[1])]; su = [c(su[0]), su[1] * e];
    }
    var comeca = Math.min(fr ? fr[0] : gu[0], gu[0]);      // o primeiro traço: é aí que tudo é medido
    return {comeca: comeca, frase: fr, guias: gu, letras: letras, letra: t(TEMPOS.letra) * (sobra < 0 ? e : 1), hachura: ha, sublinha: su};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["palavra-desenhada"] = function (p, inicio, duracao) {
    var c = Array.from(String(p.texto || "").trim()); if (!c.length) return [];
    var T = tempos(p, inicio, duracao), s = [];      // o volume de cada som mora no catálogo
    T.letras.forEach(function (t, j) { if (/\S/.test(c[j])) s.push([t, "risco.wav"]); });
    s.push([T.hachura[0], "hachura.wav"], [T.sublinha[0], "sublinha.wav"]);
    return s;
  };

window.EFEITOS["palavra-desenhada"] = function (el, p, inicio, duracao, tl) {
  var txt = String(p.texto || "").trim(); if (!txt) return;
  var C = Array.from(txt), T = tempos(p, inicio, duracao), id = "pd" + Math.round(inicio * 1000), fim = inicio + duracao;
  // o lugar pelo que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede (no vídeo o clip ainda está
  // escondido e mediria 0)
  var x0 = parseFloat(el.style.left) / 100 * 1080 || 0, y0 = parseFloat(el.style.top) / 100 * 1920 || 0;
  var w = parseFloat(el.style.width) / 100 * 1080 || 900;
  var h = parseFloat(el.style.height) / 100 * 1920 || 0;      // 0 = a cabeça no topo da área segura
  var fam = p._familia ? '"' + p._familia + '"' : "serif", peso = p._peso || 700;
  var cor = /^#[0-9A-Fa-f]{6}$/.test(p.cor || "") ? p.cor : GRAFITE, papel = /^#[0-9A-Fa-f]{6}$/.test(p.papel || "") ? p.papel : "#F2EDE3";
  var cv = document.createElement("canvas"), cx = cv.getContext("2d");
  function medir(t, px, ps) { cx.font = (ps || peso) + " " + px + "px " + fam; return cx.measureText(t).width || px * 0.6 * t.length; }
  if (document.fonts && document.fonts.load) document.fonts.load(peso + " 100px " + fam).catch(function () {});
  function no(tag, a, pai) { var n = document.createElementNS(NS, tag); for (var k in a) n.setAttribute(k, a[k]); if (pai) pai.appendChild(n); return n; }

  // a tela inteira em px: a folha cobre tudo (ela fica na frente, pelo contorno que o motor vaza)
  var svg = no("svg", {viewBox: "0 0 " + W + " " + H});
  svg.style.cssText = "position:absolute;left:" + (-x0) + "px;top:" + (-y0) + "px;width:" + W + "px;height:" + H + "px;overflow:visible";
  var defs = no("defs", {}, svg);
  var fp = no("filter", {id: id + "p", x: 0, y: 0, width: 1, height: 1}, defs);      // o dente do papel (fixo)
  no("feTurbulence", {type: "fractalNoise", baseFrequency: 0.85, numOctaves: 2, seed: 3, result: "n"}, fp);
  no("feColorMatrix", {"in": "n", type: "matrix", values: "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 " + (-DENTE * 1.4) + " " + DENTE, result: "g"}, fp);
  no("feComposite", {"in": "g", in2: "SourceGraphic", operator: "in", result: "gi"}, fp);
  no("feBlend", {"in": "SourceGraphic", in2: "gi", mode: "multiply"}, fp);
  var ft = no("filter", {id: id + "t", x: "-5%", y: "-20%", width: "110%", height: "140%"}, defs);   // o traço que treme
  var turb = no("feTurbulence", {type: "turbulence", baseFrequency: 0.035, numOctaves: 2, seed: 1, result: "t"}, ft);
  no("feDisplacementMap", {"in": "SourceGraphic", in2: "t", scale: TREME * 2, xChannelSelector: "R", yChannelSelector: "G"}, ft);
  var pat = no("pattern", {id: id + "h", width: HACHURA_PASSO, height: HACHURA_PASSO, patternUnits: "userSpaceOnUse", patternTransform: "rotate(-38)"}, defs);
  no("line", {x1: 0, y1: 0, x2: 0, y2: HACHURA_PASSO, stroke: cor, "stroke-width": HACHURA_TRACO, "stroke-linecap": "round"}, pat);
  var cpL = no("clipPath", {id: id + "l"}, defs), cpW = no("clipPath", {id: id + "w"}, defs);
  var wipe = no("rect", {x: 0, y: 0, width: 0, height: H}, cpW);

  var folha = no("rect", {x: 0, y: 0, width: W, height: H, fill: papel, filter: "url(#" + id + "p)"}, svg);
  folha.style.opacity = 0;
  var desenho = no("g", {filter: "url(#" + id + "t)"}, svg);
  var guias = [0, 1].map(function () { return no("line", {x1: -40, x2: W + 40, stroke: GRAFITE, "stroke-width": 1.6, opacity: 0.45, pathLength: 1,
    "stroke-dasharray": "1 1", "stroke-dashoffset": 1}, desenho); });
  var hach = no("g", {"clip-path": "url(#" + id + "w)"}, desenho);
  no("rect", {x: 0, y: 0, width: W, height: H, fill: "url(#" + id + "h)", "clip-path": "url(#" + id + "l)"}, hach);
  var letras = C.map(function (c) {
    var a = no("text", {fill: "none", stroke: GRAFITE, "stroke-width": TRACO, "stroke-linejoin": "round", "font-family": fam.replace(/"/g, "'"), "font-weight": peso}, desenho);
    var b = no("text", {fill: "none", stroke: GRAFITE, "stroke-width": TRACO * 0.8, opacity: PASSADA, "font-family": fam.replace(/"/g, "'"), "font-weight": peso, transform: "translate(1.6 -1.2)"}, desenho);
    var m = no("text", {"font-family": fam.replace(/"/g, "'"), "font-weight": peso}, cpL);
    a.textContent = b.textContent = m.textContent = c;
    return {a: a, b: b, m: m};
  });
  var sub = no("path", {fill: "none", stroke: cor, "stroke-width": 5, "stroke-linecap": "round", opacity: 0.9, pathLength: 1,
    "stroke-dasharray": "1 1", "stroke-dashoffset": 1}, desenho);
  var frase = p.frase ? no("text", {fill: GRAFITE, "font-family": fam.replace(/"/g, "'"), "font-weight": 400, opacity: 0.9, "text-anchor": "end"}, desenho) : null;
  if (frase) frase.textContent = p.frase;
  el.appendChild(svg);

  // as medidas, quando o primeiro traço começa, com a fonte já carregada (refeitas enquanto ela não carregou: medida com
  // outra fonte afasta as letras, a lição da Palavra que cai)
  var M = null, fonteOk = function () { return !document.fonts || !document.fonts.check || document.fonts.check(peso + " 100px " + fam); };
  function m() {
    if (M && M.ok) return M;
    var f = Math.min(TAM_MAX, w * LARGURA / medir(txt, 100) * 100), cap = ALTURA * f;
    var ff = frase ? Math.min(f * FRASE, w * LARGURA / medir(p.frase, 100, 400) * 100) : 0;   // a frase também cabe na largura
    var topo = y0 + (frase ? ff * 1.25 : 0) + cap;                 // o topo das letras nunca sobe da área segura
    var base = Math.max(topo, y0 + h - f * 0.16);                  // o pé logo acima da cabeça (o sublinhado cabe)
    var larg = medir(txt, f), ini = x0 + w / 2 - larg / 2, fl = frase ? medir(p.frase, ff, 400) : 0;
    M = {ok: fonteOk(), f: f, base: base, ini: ini, larg: larg, cap: cap, ff: ff,
         fx: Math.min(x0 + w, Math.max(ini + larg, x0 + fl)), fl: fl,      // a frase termina onde a palavra termina, sem sair da tela
         L: C.map(function (c, k) { return ini + medir(C.slice(0, k).join(""), f); }), D: f * 7};
    return M;
  }

  // a folha entra no corte (1 quadro) e fica até o fim do quadro
  tl.fromTo(folha, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, inicio);
  // os lugares, medidos quando o primeiro traço começa
  letras.forEach(function (o, k) {
    [o.a, o.b, o.m].forEach(function (t) {
      tl.set(t, {attr: {x: function () { return m().L[k].toFixed(1); }, y: function () { return m().base.toFixed(1); },
        "font-size": function () { return m().f.toFixed(1); }}}, T.comeca);
    });
    // o contorno de cada letra é riscado (duas passadas), uma depois da outra
    [o.a, o.b].forEach(function (t, j) {
      tl.fromTo(t, {attr: {"stroke-dasharray": function () { return m().D + " " + m().D; }, "stroke-dashoffset": function () { return m().D; }}},
        {attr: {"stroke-dashoffset": 0}, duration: T.letra * (j ? 1.3 : 1), ease: "power1.inOut", immediateRender: false}, T.letras[k] + j * T.letra * 0.35);
    });
  });
  guias.forEach(function (g, j) {
    tl.set(g, {attr: {y1: function () { return (j ? m().base : m().base - m().cap * 0.72).toFixed(1); },
      y2: function () { return (j ? m().base : m().base - m().cap * 0.72).toFixed(1); }}}, T.comeca);
    tl.fromTo(g, {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: T.guias[1], ease: "power2.out", immediateRender: false},
      T.guias[0] + j * T.guias[1] * 0.4);
  });
  // a hachura entra da esquerda pra direita, atrás do lápis
  tl.fromTo(wipe, {attr: {x: function () { return (m().ini - 30).toFixed(1); }, width: 0}},
    {attr: {width: function () { return (m().larg + 60).toFixed(1); }}, duration: T.hachura[1] - T.hachura[0], ease: "none", immediateRender: false}, T.hachura[0]);
  // o sublinhado, por último
  tl.set(sub, {attr: {d: function () { var o = m(), y = o.base + o.f * 0.09;
    return "M" + (o.ini - 18) + " " + (y + 4) + " Q" + (o.ini + o.larg / 2) + " " + (y - 6) + " " + (o.ini + o.larg + 22) + " " + (y + 2); }}}, T.comeca);
  tl.fromTo(sub, {attr: {"stroke-dashoffset": 1}}, {attr: {"stroke-dashoffset": 0}, duration: T.sublinha[1], ease: "power2.out", immediateRender: false}, T.sublinha[0]);
  // a frase pequena, escrita da esquerda pra direita (aparece aos poucos), acima da palavra, terminando onde ela termina
  if (frase) {
    tl.set(frase, {attr: {x: function () { return m().fx.toFixed(1); },
      y: function () { var o = m(); return (o.base - o.cap - o.ff * 0.35).toFixed(1); }, "font-size": function () { return m().ff.toFixed(1); }}},
      T.comeca);
    var ch = no("clipPath", {id: id + "f"}, defs), fr = no("rect", {x: 0, y: 0, width: 0, height: H}, ch);
    frase.setAttribute("clip-path", "url(#" + id + "f)");
    // a revelação começa um pouco antes do começo da frase (medido) e vai até a borda: medida curta nunca corta a frase
    tl.fromTo(fr, {attr: {x: function () { var o = m(); return (o.fx - o.fl * 1.15 - 10).toFixed(1); }, width: 0}},
      {attr: {width: W}, duration: T.frase[1], ease: "power1.in", immediateRender: false}, T.frase[0]);
  }
  // o traço treme a cada 3 quadros, como desenho à mão, até o corte
  for (var t = inicio, s = 2; t < fim; t += 3 * QD, s++) tl.set(turb, {attr: {seed: s}}, t);
};
})();
