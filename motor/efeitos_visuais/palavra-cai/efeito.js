/* Palavra que cai (Amanda, 2026-12-03; camada "atras"; base: a lógica de um efeito do Reel kit, reescrita aqui). Uma palavra
   forte da fala, enorme, cai do alto uma letra de cada vez: cada letra despenca, bate na linha com um baque, achata, volta
   com uma mola e quica uma vez, e a palavra inteira afunda um tiquinho a cada batida. Fica até o corte.
   O lugar é o que o editor dá pra camada "atras" (da área segura até o topo da cabeça dela, medido no recorte; em todo
   zoom, mesmo com altura 0): o topo das letras nunca sobe da área segura e pelo menos ENTRA da altura delas desce atrás
   da cabeça, que quebra o pé das letras (o motor vaza o contorno dela no efeito). No vídeo, a letra clara fica escura onde
   passa por uma parte clara da imagem (catálogo -> "escurece_no_claro"), pra nunca sumir.
   Som: um baque por letra (baque.wav nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, a página toca na prévia).
   params: texto (a palavra; vem com a palavra mais forte da fala), cor (a da letra), fonte (o motor manda _familia e
   _peso). As letras são medidas quando a primeira começa a cair, com a fonte já carregada. Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MAIUSCULAS = true;   // a palavra sai em maiúsculas (como ela escreveu, com false)
  var LARGURA = 0.98;      // da largura segura: a largura máxima da palavra
  var TAM_MAX = 370;       // px: o maior tamanho da letra (palavra curta); palavra longa diminui pra caber na largura
  var ALTURA = 0.72;       // a altura da letra maiúscula, em relação ao tamanho da fonte
  var ENTRA = 0.6;         // pelo menos isso da altura da letra fica atrás da cabeça dela (ela quebra o pé das letras)
  var PRIMEIRA = 0.35;     // s: a primeira letra bate isso depois do começo do quadro (no máximo 20% do quadro)
  var PASSO = 2 / 30;      // s: uma batida a cada dois quadros
  var QUEDA = 4 / 30;      // s: cada letra cai em quatro quadros
  var MOLA = 0.34;         // s: a mola da letra depois de bater (a última termina antes do corte)
  var PULINHO = 0.07;      // s: a subida e a descida do pulinho
  var ACHATA = [1.07, 0.84];   // a letra ao bater: mais larga e mais baixa, e volta com uma mola
  var QUIQUE = 16, AFUNDA = 7; // px: o pulinho de cada letra e o quanto a palavra afunda a cada batida
  var W = 1080, H = 1920, NS = "http://www.w3.org/2000/svg", QD = 1 / 30;

  function palavra(p) { var t = String(p.texto || "").replace(/\s+/g, " ").trim(); return MAIUSCULAS ? t.toUpperCase() : t; }
  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe, e a última letra assenta até o corte
  function tempos(p, inicio, duracao) {
    var n = Array.from(palavra(p)).length, k = Math.max(0.5, Math.min(1, duracao / 1.6)), fim = inicio + duracao;
    var queda = QUEDA * k, mola = MOLA * k, passo = PASSO * k;
    var t0 = Math.min(inicio + Math.max(queda + QD, Math.min(PRIMEIRA, duracao * 0.2)), fim - mola), batidas = [];
    if (n > 1) passo = Math.max(0, Math.min(passo, (fim - mola - t0) / (n - 1)));
    for (var j = 0; j < n; j++) batidas.push(t0 + j * passo);
    return {queda: queda, mola: mola, pulinho: PULINHO * k, batidas: batidas};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["palavra-cai"] = function (p, inicio, duracao) {
    var c = Array.from(palavra(p)), T = tempos(p, inicio, duracao), s = [];      // o volume mora no catálogo
    T.batidas.forEach(function (t, j) { if (/\S/.test(c[j])) s.push([t, "baque.wav"]); });
    return s;
  };

window.EFEITOS["palavra-cai"] = function (el, p, inicio, duracao, tl) {
  var txt = palavra(p); if (!txt) return;
  var C = Array.from(txt), T = tempos(p, inicio, duracao);
  // o lugar pelo que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede (no vídeo o clip ainda está
  // escondido e mediria 0): a linha das letras fica atrás da cabeça, as letras subindo no espaço acima dela
  var x0 = parseFloat(el.style.left) / 100 * 1080 || 0, y0 = parseFloat(el.style.top) / 100 * 1920 || 0;
  var w = parseFloat(el.style.width) / 100 * 1080 || 900;
  var h = parseFloat(el.style.height) / 100 * 1920 || 0;      // 0 = a cabeça no topo da área segura
  var fam = p._familia ? '"' + p._familia + '"' : (getComputedStyle(document.querySelector(".cap") || el).fontFamily || "sans-serif");
  var peso = p._peso || 800, cor = /^#[0-9A-Fa-f]{6}$/.test(p.cor || "") ? p.cor : "#FFFFFF";
  var cv = document.createElement("canvas"), cx = cv.getContext("2d");
  function medir(t, px) { cx.font = peso + " " + px + "px " + fam; return cx.measureText(t).width || px * 0.6 * t.length; }
  if (document.fonts && document.fonts.load) document.fonts.load(peso + " 100px " + fam).catch(function () {});

  // a tela inteira em px (o desenho sai do lugar do efeito pra cima, como a letra que vem do alto)
  var svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 " + W + " " + H);
  svg.style.cssText = "position:absolute;left:" + (-x0) + "px;top:" + (-y0) + "px;width:" + W + "px;height:" + H + "px;overflow:visible";
  var todo = document.createElementNS(NS, "g");
  var letras = C.map(function (c) {
    var cai = document.createElementNS(NS, "g"), mola = document.createElementNS(NS, "g"), t = document.createElementNS(NS, "text");
    t.setAttribute("font-family", fam.replace(/"/g, "'")); t.setAttribute("font-weight", peso); t.setAttribute("fill", cor);
    t.textContent = c; mola.appendChild(t); cai.appendChild(mola); todo.appendChild(cai);
    cai.style.opacity = 0;
    return {c: c, cai: cai, mola: mola, t: t};
  });
  svg.appendChild(todo); el.appendChild(svg);

  // as medidas, quando a primeira letra começa a cair; refeitas enquanto a fonte ainda não carregou (medida com outra
  // fonte deixava as letras afastadas umas das outras; 2026-12-03, Instrument Serif)
  var M = null, fonteOk = function () { return !document.fonts || !document.fonts.check || document.fonts.check(peso + " 100px " + fam); };
  function m() {
    if (M && M.ok) return M;
    var f = Math.min(TAM_MAX, w * LARGURA / medir(txt, 100) * 100);   // a largura manda: nunca passa das margens
    var cap = ALTURA * f;   // a linha: o topo das letras na área segura, e o pé delas atrás da cabeça
    var base = Math.max(y0 + cap, y0 + h + ENTRA * cap), ini = x0 + w / 2 - medir(txt, f) / 2;
    M = {ok: fonteOk(), f: f, base: base, L: C.map(function (c, k) { var x = ini + medir(C.slice(0, k).join(""), f); return {x: x, cx: x + medir(c, f) / 2}; })};
    return M;
  }
  function mola(k, sx, sy) { var o = m(), L = o.L[k]; return "matrix(" + sx + " 0 0 " + sy + " " + (L.cx - sx * L.cx).toFixed(2) + " " + (o.base - sy * o.base).toFixed(2) + ")"; }

  letras.forEach(function (o, k) {
    var tb = T.batidas[k], tq = tb - T.queda;
    // o lugar da letra, medido quando ela começa a cair (a fonte já carregou)
    tl.set(o.t, {attr: {x: function () { return m().L[k].x.toFixed(2); }, y: function () { return m().base.toFixed(2); },
      "font-size": function () { return m().f.toFixed(2); }}}, tq);
    // cai do alto (aparece em 1 quadro, nunca dois comandos no mesmo instante), bate, achata, volta com mola e quica
    tl.fromTo(o.cai, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, tq);
    tl.fromTo(o.cai, {y: function () { return -(m().base + 80); }}, {y: 0, duration: T.queda, ease: "power2.in", immediateRender: false}, tq);
    tl.fromTo(o.mola, {attr: {transform: function () { return mola(k, ACHATA[0], ACHATA[1]); }}},
      {attr: {transform: function () { return mola(k, 1, 1); }}, duration: T.mola, ease: "elastic.out(1, 0.45)", immediateRender: false}, tb);
    tl.to(o.cai, {y: -QUIQUE, duration: T.pulinho, ease: "power2.out"}, tb + QD);
    tl.to(o.cai, {y: 0, duration: T.pulinho, ease: "power2.in"}, tb + QD + T.pulinho);
    tl.fromTo(todo, {y: AFUNDA}, {y: 0, duration: 0.12, ease: "power2.out", immediateRender: false}, tb);
  });
};
})();
