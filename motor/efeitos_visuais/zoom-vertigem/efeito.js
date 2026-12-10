/* Zoom vertigem (Amanda, 2026-12-05; camada "fundo"; base: a lógica de um efeito do Reel kit, reescrita aqui). O efeito
   do Hitchcock no "eu percebi": ela fica do mesmo tamanho e no mesmo lugar, falando, e a sala atrás dela corre pra
   frente, cresce a partir de um ponto atrás da cabeça, com o rastro de movimento só na sala; segura um tempinho e volta
   antes do corte.
   O motor entrega pronta, dentro da caixa do efeito (a tela inteira), a sala dela sem ela no quadro (o vídeo de classe
   "sala", com o zoom do corte) e põe ela de volta na frente, recortada, com os pixels do próprio vídeo: este arquivo só
   mexe na sala. Sons: o vento que sobe no avanço, a pancada grave na chegada e o vento curto na volta (nesta pasta; o
   motor põe no vídeo pelo EFEITOS_SONS).
   params: sons; _rosto ([[t, cx, cy, rx, ry]] em fração da tela, o rosto dela no quadro, pelo motor). Só tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md.
   O que se ajusta mora aqui no topo: */
(function () {
  var ESCALA = 1.32;            // quanto a sala cresce no ponto mais alto (1 = nada)
  var ATRAS = 0.35;             // o ponto de onde a sala cresce: acima do meio do rosto, em meias-alturas do rosto (atrás da cabeça)
  var DESFOQUE = 5;             // px: o rastro de movimento na sala, no ponto mais rápido
  var TEMPOS = {vai: [0.06, 0.62], fica: 0.20, volta: 0.28};
                                // s: quando o avanço começa e quanto dura, quanto ele segura lá e quanto dura a volta
                                // (em quadro curto tudo encolhe junto e a volta acaba um quadro antes do corte)
  var W = 1080, H = 1920, QD = 1 / 30;

  // os tempos: a mesma conta pro movimento e pros sons
  function tempos(inicio, duracao) {
    var total = TEMPOS.vai[0] + TEMPOS.vai[1] + TEMPOS.fica + TEMPOS.volta,
        k = Math.min(1, Math.max(duracao - QD, 0.3) / total), t0 = inicio + TEMPOS.vai[0] * k;
    var o = {vai: [t0, TEMPOS.vai[1] * k]};
    o.chega = t0 + o.vai[1];
    o.volta = [o.chega + TEMPOS.fica * k, TEMPOS.volta * k];
    return o;
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["zoom-vertigem"] = function (p, inicio, duracao) {
    var T = tempos(inicio, duracao);
    return [[T.vai[0], "avanca.wav"], [T.chega - 0.02, "chega.wav"], [T.volta[0], "volta.wav"]];
  };

  // o ponto atrás da cabeça na hora da chegada (o rosto que o motor manda); sem rosto, um lugar de fábrica
  function centro(p, t) {
    var r = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[4] > 0; });
    if (!r.length) return [0.5 * W, 0.3 * H];
    var m = r.reduce(function (a, x) { return Math.abs(x[0] - t) < Math.abs(a[0] - t) ? x : a; });
    return [m[1] * W, (m[2] - ATRAS * m[4]) * H];
  }

  window.EFEITOS["zoom-vertigem"] = function (el, p, inicio, duracao, tl) {
    var sala = el.querySelector(".sala");
    if (!sala) return;
    var T = tempos(inicio, duracao), c = centro(p, T.chega);
    gsap.set(sala, {transformOrigin: c[0].toFixed(1) + "px " + c[1].toFixed(1) + "px"});
    // o avanço: devagar no começo, cada vez mais rápido, chega firme
    tl.fromTo(sala, {scale: 1}, {scale: ESCALA, duration: T.vai[1], ease: "power3.in", immediateRender: false}, T.vai[0]);
    tl.fromTo(sala, {filter: "blur(0px)"}, {filter: "blur(" + DESFOQUE + "px)", duration: T.vai[1], ease: "power3.in", immediateRender: false}, T.vai[0]);
    tl.to(sala, {filter: "blur(0px)", duration: Math.min(0.12, T.volta[0] - T.chega), ease: "power2.out"}, T.chega);
    // a volta: a sala volta pro lugar antes do corte, com um rastro curto no meio
    tl.to(sala, {scale: 1, duration: T.volta[1], ease: "power2.inOut"}, T.volta[0]);
    tl.to(sala, {filter: "blur(" + (DESFOQUE * 0.6) + "px)", duration: T.volta[1] / 2, ease: "power1.in"}, T.volta[0]);
    tl.to(sala, {filter: "blur(0px)", duration: T.volta[1] / 2, ease: "power1.out"}, T.volta[0] + T.volta[1] / 2);
  };
})();
