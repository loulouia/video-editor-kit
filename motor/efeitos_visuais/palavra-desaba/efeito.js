/* Palavra que desaba (Amanda, 2026-12-06; camada "atras"; base: a lógica de um efeito do Reel kit, reescrita aqui). Uma
   palavra forte da fala, enorme, cai INTEIRA do alto e bate atrás da cabeça dela com um baque só: achata, volta com uma
   mola e dá um pulinho. Fica de pé até perto do corte; aí o chão cede: a palavra treme, e as letras se soltam do meio pras
   pontas, uma a cada dois quadros: cada uma tomba pra fora sobre o próprio pé, despenca girando e some atrás dela ou
   abaixo da tela; a palavra que sobra dá um tranco a cada letra que sai. A última some um quadro antes do corte.
   O lugar é o que o editor dá pra camada "atras" (da área segura até o topo da cabeça dela, medido no recorte; em todo
   zoom, mesmo com altura 0): o topo das letras nunca sobe da área segura e pelo menos ENTRA da altura delas desce atrás
   da cabeça (o motor vaza o contorno dela no efeito, então as letras que caem passam atrás do corpo dela). No vídeo, a
   letra clara fica escura onde passa por uma parte clara da imagem (catálogo -> "escurece_no_claro"), pra nunca sumir.
   Sons (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, a página toca na prévia): baque.wav quando a palavra bate,
   estalo.wav quando o chão cede, desaba.wav quando as letras despencam.
   params: texto (a palavra; vem com a palavra mais forte da fala), cor (a da letra), fonte (o motor manda _familia e
   _peso). As letras são medidas quando a palavra começa a cair, com a fonte já carregada. Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var MAIUSCULAS = true;   // a palavra sai em maiúsculas (como ela escreveu, com false)
  var LARGURA = 0.98;      // da largura segura: a largura máxima da palavra
  var TAM_MAX = 330;       // px: o maior tamanho da letra (palavra curta); palavra longa diminui pra caber na largura
  var ALTURA = 0.72;       // a altura da letra maiúscula, em relação ao tamanho da fonte
  var ENTRA = 0.55;        // pelo menos isso da altura da letra fica atrás da cabeça dela (ela quebra o pé das letras)
  // a chegada: a palavra inteira cai do alto e bate
  var PRIMEIRA = 0.3;      // s: a palavra bate isso depois do começo do quadro (no máximo 15% do quadro)
  var QUEDA = 6 / 30;      // s: a palavra cai em seis quadros (acelerando, como um peso)
  var ACHATA = [1.06, 0.8];    // a palavra ao bater: mais larga e mais baixa, e volta com uma mola
  var QUIQUE = 18;         // px: o pulinho depois da batida
  var ASSENTA = 0.5;       // s: depois da batida, pelo menos isso parada antes do chão ceder
  // a queda: o chão cede perto do corte
  var TREME = 5 / 30;      // s: a palavra treme antes de soltar a primeira letra
  var TREMOR = [-7, 6, -4, 2, 0];  // px: o tremor pros lados, um valor por quadro
  var PASSO = 2 / 30;      // s: uma letra se solta a cada dois quadros...
  var ESPALHA = 0.55;      // s: ...mas todas se soltam nesse tempo, no máximo (palavra longa solta mais rápido)
  var TOMBA = 4 / 30;      // s: cada letra tomba sobre o pé antes de cair
  var TOMBO = 11;          // graus: o quanto ela tomba pra fora
  var CAI = 0.55;          // s: o tempo da letra despencando até sumir
  var GIRO = 38;           // graus: o quanto ela gira até sumir
  var DERIVA = 70;         // px: o quanto ela anda pra fora enquanto cai (as das pontas andam mais)
  var TRANCO = 5;          // px: a palavra que sobra afunda isso a cada letra que se solta
  var NECESSARIO = 2.4;    // s: o quadro em que tudo cabe no tempo de fábrica; quadro mais curto encolhe tudo junto
  var W = 1080, H = 1920, NS = "http://www.w3.org/2000/svg", QD = 1 / 30;

  function palavra(p) { var t = String(p.texto || "").replace(/\s+/g, " ").trim(); return MAIUSCULAS ? t.toUpperCase() : t; }
  // a ordem em que as letras se soltam: do meio pras pontas, a da esquerda antes (os espaços não contam)
  function ordem(C) {
    var meio = (C.length - 1) / 2, idx = [];
    C.forEach(function (c, k) { if (/\S/.test(c)) idx.push(k); });
    return idx.sort(function (a, b) { return Math.abs(a - meio) - Math.abs(b - meio) || a - b; });
  }
  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto, e a última letra some 1 quadro
  // antes do corte
  function tempos(p, inicio, duracao) {
    var C = Array.from(palavra(p)), O = ordem(C), n = O.length, k = Math.min(1, duracao / NECESSARIO);
    var fim = inicio + duracao - QD, queda = Math.max(QD, QUEDA * k);
    var bate = inicio + Math.max(queda + QD, Math.min(PRIMEIRA, duracao * 0.15));
    var passo = n > 1 ? Math.min(PASSO, ESPALHA / (n - 1)) : 0;
    var parte = [TREME, passo, TOMBA, CAI].map(function (x) { return x * k; });
    var total = function (q) { return q[0] + (n - 1) * q[1] + q[2] + q[3]; };
    var cabe = fim - (bate + ASSENTA * k);                     // o tempo que sobra pra queda depois de assentar
    if (total(parte) > cabe) { var f = Math.max(0.05, cabe) / total(parte); parte = parte.map(function (x) { return x * f; }); }
    var racha = fim - total(parte), solta = {};
    O.forEach(function (j, i) { solta[j] = racha + parte[0] + i * parte[1]; });
    return {queda: queda, bate: bate, racha: racha, treme: parte[0], passo: parte[1], tomba: parte[2], cai: parte[3],
            ordem: O, solta: solta, fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["palavra-desaba"] = function (p, inicio, duracao) {
    if (!palavra(p)) return [];
    var T = tempos(p, inicio, duracao);                                   // o volume mora no catálogo
    return [[T.bate, "baque.wav"], [T.racha, "estalo.wav"], [T.racha + T.treme, "desaba.wav"]];
  };

window.EFEITOS["palavra-desaba"] = function (el, p, inicio, duracao, tl) {
  var txt = palavra(p); if (!txt) return;
  var C = Array.from(txt), T = tempos(p, inicio, duracao), meio = (C.length - 1) / 2;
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

  // a tela inteira em px (a palavra vem do alto e as letras caem até o pé da tela, atrás dela)
  var svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "0 0 " + W + " " + H);
  svg.style.cssText = "position:absolute;left:" + (-x0) + "px;top:" + (-y0) + "px;width:" + W + "px;height:" + H + "px;overflow:visible";
  // todo: a queda, o pulinho e o tremor · sobra: o tranco a cada letra que sai · achata: a mola da batida
  var todo = document.createElementNS(NS, "g"), sobra = document.createElementNS(NS, "g"), achata = document.createElementNS(NS, "g");
  todo.style.opacity = 0; todo.appendChild(sobra); sobra.appendChild(achata);
  var letras = C.map(function (c) {
    var solta = document.createElementNS(NS, "g"), t = document.createElementNS(NS, "text");
    t.setAttribute("font-family", fam.replace(/"/g, "'")); t.setAttribute("font-weight", peso); t.setAttribute("fill", cor);
    t.textContent = c; solta.appendChild(t); achata.appendChild(solta);
    solta.setAttribute("transform", "translate(0 0) rotate(0 0 0)");
    return {c: c, solta: solta, t: t};
  });
  svg.appendChild(todo); el.appendChild(svg);

  // as medidas, quando a palavra começa a cair; refeitas enquanto a fonte ainda não carregou (medida com outra fonte
  // deixava as letras afastadas umas das outras)
  var M = null, fonteOk = function () { return !document.fonts || !document.fonts.check || document.fonts.check(peso + " 100px " + fam); };
  function m() {
    if (M && M.ok) return M;
    var f = Math.min(TAM_MAX, w * LARGURA / medir(txt, 100) * 100);   // a largura manda: nunca passa das margens
    var cap = ALTURA * f;   // a linha: o topo das letras na área segura, e o pé delas atrás da cabeça
    var base = Math.max(y0 + cap, y0 + h + ENTRA * cap), ini = x0 + w / 2 - medir(txt, f) / 2;
    M = {ok: fonteOk(), f: f, cap: cap, base: base, meio: x0 + w / 2,
         L: C.map(function (c, k) { var x = ini + medir(txt.slice(0, k), f); return {x: x, x1: x + medir(c, f)}; })};
    return M;
  }
  // a palavra achatada sobre a linha, a partir do meio dela
  function mola(sx, sy) { var o = m(); return "matrix(" + sx + " 0 0 " + sy + " " + (o.meio - sx * o.meio).toFixed(2) + " " + (o.base - sy * o.base).toFixed(2) + ")"; }
  // a letra k solta: andou (dx, dy) e girou `a` graus sobre o pé de fora (o canto de baixo do lado em que ela tomba)
  function giro(k, dx, dy, a) {
    var o = m(), L = o.L[k], px = k < meio ? L.x : L.x1;
    return "translate(" + dx.toFixed(2) + " " + dy.toFixed(2) + ") rotate(" + a.toFixed(2) + " " + px.toFixed(2) + " " + o.base.toFixed(2) + ")";
  }

  // ---- a chegada: a palavra inteira cai do alto (aparece em 1 quadro), bate, achata, volta com mola e dá um pulinho
  var tq = T.bate - T.queda;
  letras.forEach(function (o, k) {
    tl.set(o.t, {attr: {x: function () { return m().L[k].x.toFixed(2); }, y: function () { return m().base.toFixed(2); },
      "font-size": function () { return m().f.toFixed(2); }}}, tq);
  });
  tl.fromTo(todo, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, tq);
  tl.fromTo(todo, {y: function () { return -(m().base + 80); }}, {y: 0, duration: T.queda, ease: "power2.in", immediateRender: false}, tq);
  tl.fromTo(achata, {attr: {transform: function () { return mola(ACHATA[0], ACHATA[1]); }}},
    {attr: {transform: function () { return mola(1, 1); }}, duration: Math.min(0.4, Math.max(QD, T.racha - T.bate)), ease: "elastic.out(1, 0.45)",
     immediateRender: false}, T.bate);
  var hop = Math.min(0.08, Math.max(QD, (T.racha - T.bate) / 4));
  tl.fromTo(todo, {y: 0}, {y: -QUIQUE, duration: hop, ease: "power2.out", immediateRender: false}, T.bate + QD);
  tl.fromTo(todo, {y: -QUIQUE}, {y: 0, duration: hop, ease: "power2.in", immediateRender: false}, T.bate + QD + hop);

  // ---- o chão cede: a palavra treme pros lados, um valor por quadro
  var q = T.treme / TREMOR.length, antes = 0;
  TREMOR.forEach(function (v, i) {
    tl.fromTo(todo, {x: antes}, {x: v, duration: q, ease: "none", immediateRender: false}, T.racha + i * q);
    antes = v;
  });

  // ---- as letras se soltam do meio pras pontas: tombam sobre o pé de fora, despencam girando e somem
  T.ordem.forEach(function (k, i) {
    var lado = k < meio ? -1 : 1, ts = T.solta[k];
    var ponta = Math.min(1, Math.abs(k - meio) / Math.max(1, meio));        // 0 no meio, 1 nas pontas
    var dx = lado * DERIVA * (0.5 + 0.5 * ponta), a1 = lado * TOMBO, a2 = lado * (GIRO + 10 * ponta);
    var desce = function () { var o = m(); return H - o.base + o.cap + 260; };   // o topo da letra passa do pé da tela
    tl.fromTo(letras[k].solta, {attr: {transform: function () { return giro(k, 0, 0, 0); }}},
      {attr: {transform: function () { return giro(k, 0, 0, a1); }}, duration: T.tomba, ease: "power1.in", immediateRender: false}, ts);
    tl.fromTo(letras[k].solta, {attr: {transform: function () { return giro(k, 0, 0, a1); }}},
      {attr: {transform: function () { return giro(k, dx, desce(), a2); }}, duration: T.cai, ease: "power2.in", immediateRender: false}, ts + T.tomba);
    // some nos 2 últimos quadros da queda (já longe, atrás dela ou no pé da tela)
    var some = Math.min(2 * QD, T.cai / 2);
    tl.fromTo(letras[k].solta, {opacity: 1}, {opacity: 0, duration: some, ease: "none", immediateRender: false}, ts + T.tomba + T.cai - some);
    // a palavra que sobra dá um tranco a cada letra que sai (só enquanto ainda sobra letra)
    if (i < T.ordem.length - 1 && T.passo > 0)
      tl.fromTo(sobra, {y: TRANCO}, {y: 0, duration: Math.max(QD, Math.min(0.1, T.passo)), ease: "power2.out", immediateRender: false}, ts);
  });
};
})();
