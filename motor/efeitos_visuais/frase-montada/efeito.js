/* Frase montada (Amanda, 2026-12-05; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). O gancho
   escrito enorme atrás dela: no corte o fundo fica escuro e a frase se monta em duas linhas grandes, a cabeça dela
   quebrando a de baixo. A 1ª linha assenta, a 2ª carimba letra por letra, e cada linha nova entra na hora em que ela fala
   a primeira palavra dela: a de cima empurra a anterior pela máscara (e a de baixo sai junto, então a leitura nunca fica
   fora de ordem), a de baixo sobe letra por letra ou abre de larga. A última linha sai na cor de destaque. Segura até o
   corte.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), ela recortada (classe "voce") e o próprio vídeo dela
   (classe "original", até o fundo escurecer: sem emenda); e os dados do quadro: p._palavras ([[palavra, começo, fim]]),
   p._rosto ([[t, cx, cy, rx, ry]]), p._cabeca (o topo da cabeça, medido no recorte) e p._ligacao (a lista única das palavras de ligação: uma linha nunca termina nelas).
   As linhas ficam entre o fundo e ela. Som: a pancada do fundo entrando (nesta pasta; o motor põe no vídeo pelo
   EFEITOS_SONS, só pela duração do quadro, então a prévia e o vídeo batem).
   params: texto (a frase), fonte (o motor manda _familia e _peso), cor (as letras), destaque (a última linha), fundo, sons.
   As letras são medidas quando cada linha entra, com a fonte já carregada. Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MAIUSCULAS = true;        // a frase sai em maiúsculas (como ela escreveu, com false)
  var LETRAS = 10;              // letras por linha, no máximo (palavra maior fica sozinha e diminui pra caber)
  var LARGURA = 968;            // px: a largura máxima de uma linha (56 px de margem de cada lado)
  var TAM = {cima: 260, baixo: 380};
                                // px: o maior tamanho da letra na linha de cima e na de baixo (a de baixo é a maior)
  var TOPO = 0.12;              // fração da tela: a área segura do Instagram em cima (as letras nunca sobem dela)
  var ENTRA = 0.6;              // da altura da letra da linha de baixo, isso fica atrás da cabeça dela
  var VAO = 0.26;               // o vão entre as duas linhas, em vezes o tamanho da de cima (cabe o acento e a cedilha)
  var ESPACO = -0.02;           // em: o espaço entre as letras (apertado, como título)
  var ASSENTA = 1.08;           // a 1ª linha entra um tiquinho maior e assenta
  var CARIMBO = [1.38, 2 / 30]; // a 2ª linha: cada letra carimba a partir desse tamanho, uma a cada dois quadros
  var EMPURRA = 0.3;            // s: uma linha empurrando a outra pela máscara
  var ADIANTA = 0.04;           // s: cada linha começa isso antes da palavra dela
  var INTERVALO = 0.24;         // s: o mínimo entre duas linhas (palavras muito juntas esperam)
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  function sem(s) { return String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9%$&]/g, ""); }
  // as linhas: no máximo LETRAS letras cada; uma palavra de ligação nunca termina uma linha (vai pra seguinte, se couber)
  function linhas(p) {
    var lig = {}, L = [], cur = [];
    (p._ligacao || []).forEach(function (w) { lig[sem(w)] = 1; });
    String(p.texto || "").replace(/\s+/g, " ").trim().split(" ").filter(Boolean).forEach(function (w) {
      if (cur.length && cur.concat([w]).join(" ").length > LETRAS) { L.push(cur); cur = []; }
      cur.push(w);
    });
    if (cur.length) L.push(cur);
    for (var i = 0; i < L.length - 1; i++)
      while (L[i].length > 1 && lig[sem(L[i][L[i].length - 1])] && (L[i][L[i].length - 1] + " " + L[i + 1].join(" ")).length <= LETRAS + 4)
        L[i + 1].unshift(L[i].pop());
    return L;
  }
  // os tempos (s contados do começo do quadro): a 1ª linha logo depois do corte (com o fundo já escuro); as outras na 1ª palavra delas na fala, em ordem;
  // palavra que não está na fala: no meio do caminho até a próxima; quadro curto: tudo encolhe e termina antes do corte
  function tempos(p, L, duracao) {
    var falas = p._palavras || [], k = 0, t = [];
    L.forEach(function (ln, i) {
      var achou = null;
      for (var j = k; j < Math.min(falas.length, k + 8); j++) if (sem(falas[j][0]) === sem(ln[0])) { achou = j; break; }
      if (achou !== null) { t.push(i ? falas[achou][1] - ADIANTA : QD); k = achou + ln.length; } else t.push(i ? null : QD);
    });
    // a linha falada já em cima do corte (a fala do quadro seguinte) sai: não dá tempo de ler
    while (L.length > 1 && t[L.length - 1] !== null && t[L.length - 1] > duracao - 0.3) { L.pop(); t.pop(); }
    var fim = Math.max(0.3, duracao - 0.35);
    for (var i = 1; i < t.length; i++) {
      if (t[i] === null) {
        var prox = null, d = 1;
        for (var j = i + 1; j < t.length; j++) if (t[j] !== null) { prox = t[j]; d = j - i + 1; break; }
        t[i] = t[i - 1] + ((prox === null ? fim : prox) - t[i - 1]) / (prox === null ? t.length - i : d);
      }
      t[i] = Math.max(t[i], t[i - 1] + INTERVALO);
    }
    var ult = t[t.length - 1];
    if (ult > fim) t = t.map(function (x) { return x * fim / ult; });
    return t;
  }
  // o jeito de cada linha entrar: em cima (par) assenta e depois empurra; embaixo (ímpar) carimba, depois sobe e abre
  function jeito(i) { return i % 2 === 0 ? (i ? "empurra" : "assenta") : (i === 1 ? "carimba" : (i % 4 === 3 ? "sobe" : "abre")); }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["frase-montada"] = function (p, inicio, duracao) { return [[inicio, "entra.wav"]]; };

window.EFEITOS["frase-montada"] = function (el, p, inicio, duracao, tl) {
  var voce = el.querySelector(".voce"), orig = el.querySelector(".original"), sala = el.querySelector(".sala");
  var L = linhas(p); if (!voce || !L.length) return;
  var T = tempos(p, L, duracao).map(function (x) { return inicio + x; }), doc = el.ownerDocument;
  var fam = p._familia ? '"' + p._familia + '"' : "sans-serif", peso = p._peso || 800;
  var cor = /^#[0-9A-Fa-f]{6}$/.test(p.cor || "") ? p.cor : "#F5F3EF";
  var dest = /^#[0-9A-Fa-f]{6}$/.test(p.destaque || "") ? p.destaque : cor;
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  var cv = doc.createElement("canvas"), cx = cv.getContext("2d");
  function larg(t, f) { cx.font = peso + " " + f + "px " + fam; return cx.measureText(t).width + ESPACO * f * Array.from(t).length; }
  if (doc.fonts && doc.fonts.load) doc.fonts.load(peso + " 100px " + fam).catch(function () {});

  // a pilha: o vídeo dela (até o fundo entrar), o fundo, as linhas e ela por cima (a cabeça quebra a linha de baixo)
  if (sala) sala.style.opacity = 0;
  if (orig) { orig.style.cssText = CHEIA + "object-fit:cover;"; el.appendChild(orig); }
  var fundo = doc.createElement("div");
  fundo.style.cssText = CHEIA + "background:" + (/^#[0-9A-Fa-f]{6}$/.test(p.fundo || "") ? p.fundo : "#141414") + ";opacity:0";
  el.appendChild(fundo);
  var svg = doc.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 " + W + " " + H);
  svg.style.cssText = CHEIA + "overflow:visible";
  var defs = doc.createElementNS(NS, "defs"); svg.appendChild(defs);
  el.appendChild(svg);
  voce.style.cssText = CHEIA + "object-fit:cover;";
  el.appendChild(voce);

  function no(pai, tag, at) { var e = doc.createElementNS(NS, tag); for (var k in at) e.setAttribute(k, at[k]); pai.appendChild(e); return e; }
  var id = "fm" + Math.round(inicio * 1000);
  var LN = L.map(function (ws, i) {
    var txt = ws.join(" "); if (MAIUSCULAS) txt = txt.toUpperCase();
    var j = jeito(i), cp = no(defs, "clipPath", {id: id + "_" + i}), r = no(cp, "rect", {x: 0, y: 0, width: W, height: 0});
    var g = no(svg, "g", {"clip-path": "url(#" + id + "_" + i + ")"}), mov = no(g, "g", {});
    var tx = {"font-family": fam.replace(/"/g, "'"), "font-weight": peso, fill: i === L.length - 1 && L.length > 1 ? dest : cor};
    var letras = null, t1 = null;
    if (j === "carimba" || j === "sobe") {
      letras = Array.from(txt).map(function (c) {
        var lg = no(mov, "g", {}), t = no(lg, "text", tx); t.textContent = c; lg.style.opacity = 0;
        return {c: c, g: lg, t: t};
      });
    } else {
      t1 = no(mov, "text", Object.assign({"text-anchor": "middle", x: W / 2}, tx)); t1.textContent = txt; mov.style.opacity = 0;
    }
    return {i: i, txt: txt, j: j, cima: i % 2 === 0, r: r, mov: mov, letras: letras, t1: t1};
  });

  // as medidas, quando cada linha entra (a fonte já carregou); refeitas enquanto a fonte ainda não carregou
  var M = null, fonteOk = function () { return !doc.fonts || !doc.fonts.check || doc.fonts.check(peso + " 100px " + fam); };
  function m() {
    if (M && M.ok) return M;
    cx.font = peso + " 100px " + fam;
    var cap = (cx.measureText("H").actualBoundingBoxAscent || 72) / 100;
    var rs = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[4] > 0; });
    // o topo da cabeça: o medido no recorte (p._cabeca); sem ele, o mais alto do mapa do rosto
    var cab = (p._cabeca > 0 ? p._cabeca : rs.length ? Math.min.apply(null, rs.map(function (x) { return x[2] - x[4]; })) : 0.34) * H;
    var precisa = cap * TAM.cima + VAO * TAM.cima + (1 - ENTRA) * cap * TAM.baixo;
    var k = Math.max(0.4, Math.min(1, (cab - TOPO * H) / precisa)), fU = TAM.cima * k, fL = TAM.baixo * k;
    var baseU = cab - (1 - ENTRA) * cap * fL - VAO * fU;          // a linha de cima: o pé dela; a de baixo começa VAO abaixo
    M = {ok: fonteOk(), cap: cap, baseU: baseU, topoL: baseU + VAO * fU, L: LN.map(function (o) {
      var f = Math.min(o.cima ? fU : fL, LARGURA / larg(o.txt, 100) * 100);
      var base = o.cima ? baseU : baseU + VAO * fU + cap * f;
      var x0 = W / 2 - larg(o.txt, f) / 2, xs = o.letras ? o.letras.map(function (l, n) { return x0 + larg(Array.from(o.txt).slice(0, n).join(""), f); }) : null;
      var ws = o.letras ? o.letras.map(function (l) { return larg(l.c, f); }) : null;
      // a máscara: em cima, do acento até a cedilha; embaixo, do acento até bem abaixo (a cabeça cobre)
      var top = base - (cap + (o.cima ? 0.34 : 0.28)) * f, bot = base + (o.cima ? 0.2 : 0.45) * f;
      return {f: f, base: base, xs: xs, ws: ws, top: top, alt: bot - top, fora: 1.6 * f};
    })};
    return M;
  }
  function G(i) { return m().L[i]; }
  function mat(sx, sy, ox, oy, dx, dy) { return "matrix(" + sx + " 0 0 " + sy + " " + (ox - sx * ox + (dx || 0)).toFixed(2) + " " + (oy - sy * oy + (dy || 0)).toFixed(2) + ")"; }
  var ZERO = "matrix(1 0 0 1 0 0)";
  function desce(i, s) { return function () { return "matrix(1 0 0 1 0 " + (s * G(i).fora).toFixed(2) + ")"; }; }

  // a linha i no lugar (medida quando ela entra): a máscara, o tamanho e onde fica cada letra
  function arma(o, t) {
    var i = o.i;
    tl.set(o.r, {attr: {y: function () { return G(i).top.toFixed(2); }, height: function () { return G(i).alt.toFixed(2); }}}, t);
    var fs = function () { return G(i).f.toFixed(2); }, ls = function () { return (ESPACO * G(i).f).toFixed(2); };
    if (o.t1) tl.set(o.t1, {attr: {y: function () { return G(i).base.toFixed(2); }, "font-size": fs, "letter-spacing": ls}}, t);
    else o.letras.forEach(function (l, n) {
      tl.set(l.t, {attr: {x: function () { return G(i).xs[n].toFixed(2); }, y: function () { return G(i).base.toFixed(2); }, "font-size": fs}}, t);
    });
  }
  // a linha i sai: a de cima é empurrada pra cima pela de baixo; a de baixo cai atrás da cabeça dela, letra por letra
  // (nunca atravessa a de cima)
  function sai(o, t) {
    var i = o.i;
    if (o.cima)
      tl.fromTo(o.mov, {attr: {transform: ZERO}}, {attr: {transform: desce(i, -1)}, duration: EMPURRA, ease: "expo.out", immediateRender: false}, t);
    else if (o.j === "abre")
      tl.fromTo(o.mov, {opacity: 1, attr: {transform: ZERO}}, {opacity: 0, attr: {transform: function () {
        return "matrix(1 0 0 1 0 " + (0.8 * G(i).f).toFixed(2) + ")"; }}, duration: 0.16, ease: "power2.in", immediateRender: false}, t);
    else o.letras.forEach(function (l, n) {
      tl.fromTo(l.g, {opacity: 1, attr: {transform: ZERO}}, {opacity: 0, attr: {transform: function () {
        return "matrix(1 0 0 1 0 " + (0.8 * G(i).f).toFixed(2) + ")"; }}, duration: 0.16, ease: "power2.in", immediateRender: false}, t + n * 0.015);
    });
  }

  // o fundo escurece no corte (em 1 quadro: nunca dois comandos no mesmo instante)
  tl.fromTo(fundo, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, inicio);
  LN.forEach(function (o, i) {
    var t = T[i], prox = i + 1 < T.length ? T[i + 1] : inicio + duracao;
    arma(o, t);
    if (o.cima && i >= 2) { sai(LN[i - 2], t); sai(LN[i - 1], t - 0.02); }
    if (o.j === "assenta") {
      tl.fromTo(o.mov, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, t);
      tl.fromTo(o.mov, {attr: {transform: function () { return mat(ASSENTA, ASSENTA, W / 2, G(i).base); }}},
        {attr: {transform: ZERO}, duration: 0.4, ease: "power2.out", immediateRender: false}, t);
    } else if (o.j === "empurra") {
      tl.fromTo(o.mov, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, t);
      tl.fromTo(o.mov, {attr: {transform: desce(i, 1)}}, {attr: {transform: ZERO}, duration: EMPURRA, ease: "expo.out", immediateRender: false}, t);
    } else if (o.j === "abre") {
      tl.fromTo(o.mov, {opacity: 0, attr: {transform: mat(1.45, 1, W / 2, 0)}},
        {opacity: 1, attr: {transform: ZERO}, duration: Math.max(0.12, Math.min(0.24, prox - t - 0.04)), ease: "expo.out", immediateRender: false}, t);
    } else {
      // as letras terminam de entrar antes da linha seguinte (que tira esta): nada fica pela metade na tela
      var n = o.letras.length, dur = o.j === "carimba" ? 0.2 : Math.max(0.12, Math.min(0.34, prox - t - 0.1));
      var passo = Math.max(0, Math.min(o.j === "carimba" ? CARIMBO[1] : 0.03, (prox - t - 0.04 - dur) / Math.max(1, n - 1)));
      o.letras.forEach(function (l, k) {
        var tk = t + k * passo;
        if (o.j === "carimba") {
          var s = CARIMBO[0];
          tl.fromTo(l.g, {opacity: 0, attr: {transform: function () {
              var g = G(i); return mat(s, s, g.xs[k] + g.ws[k] / 2, g.base, 0, -0.06 * g.f); }}},
            {opacity: 1, attr: {transform: ZERO}, duration: dur, ease: "power4.out", immediateRender: false}, tk);
        } else {
          tl.fromTo(l.g, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, tk);
          tl.fromTo(l.g, {attr: {transform: desce(i, 1)}}, {attr: {transform: ZERO}, duration: dur, ease: "expo.out", immediateRender: false}, tk);
        }
      });
    }
  });
};
})();
