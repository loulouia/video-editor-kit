/* Brilhos (camada "acima"; 2026-11-30). Estrelinhas de 4 pontas (desenhadas, sem emoji) piscam e giram acima da
   cabeça. Tempos fixos, só tweens na `tl`. params: cor. Contrato: motor/efeitos_visuais/CONTRATO.md.
   O que se ajusta mora aqui no topo: */
(function () {
  var X = [14, 34, 52, 72, 88, 24, 62, 80];          // % da largura: onde cada estrela fica
  var Y = [60, 30, 70, 25, 55, 80, 45, 85];          // % da altura da caixa
  var S = [1, 0.7, 1.2, 0.8, 1, 0.6, 0.9, 0.7];      // o tamanho de cada uma
  var TAM_MAX = 90;                                  // px: a maior estrela
  var BRILHO = 12;                                   // px: o brilho em volta (na cor escolhida)
  var ACENDE = 0.25, APAGA = 0.3, PAUSA = 0.88;      // s: acende, apaga e o passo mínimo entre piscadas
  var ACESA = 0.03;                                  // s: o instante acesa entre acender e apagar

  window.EFEITOS["brilhos"] = function (el, p, inicio, duracao, tl) {
    // o tamanho pelo lugar que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede: no vídeo o clip
    // ainda está escondido quando o efeito é montado (media 0 e o efeito saía do tamanho errado; 2026-11-30)
    var h = parseFloat(el.style.height) / 100 * 1920 || 400;
    var cor = p.cor || "#fff", fim = inicio + duracao;
    for (var k = 0; k < X.length; k++) {
      var tam = Math.round(Math.min(TAM_MAX, h * 0.22) * S[k]);
      var e = document.createElement("div");
      e.innerHTML = '<svg viewBox="0 0 100 100" width="' + tam + '" height="' + tam + '"><path d="M50 0 C54 38 62 46 100 50 ' +
        'C62 54 54 62 50 100 C46 62 38 54 0 50 C38 46 46 38 50 0Z" fill="' + cor + '"/></svg>';
      e.style.cssText = "position:absolute;left:" + X[k] + "%;top:" + Y[k] + "%;width:" + tam + "px;height:" + tam + "px;" +
        "margin:-" + tam / 2 + "px 0 0 -" + tam / 2 + "px;opacity:0;filter:drop-shadow(0 0 " + BRILHO + "px " + cor + ");";
      el.appendChild(e);
      tl.set(e, { opacity: 0, scale: 0, rotation: 0 }, Math.max(0, inicio - 0.001));
      // quadro curto (0,3 s) também pisca: cada estrela pisca pelo menos uma vez, no tempo que o quadro tem
      var on = Math.min(ACENDE, duracao * 0.35), off = Math.min(APAGA, duracao * 0.4), passo = Math.max(PAUSA, on + off + 0.2);
      var t = Math.min(inicio + (k * 0.07) % Math.max(0.02, duracao * 0.25), fim - on - ACESA - off);
      do {
        tl.to(e, { opacity: 1, scale: 1, rotation: 45, duration: on, ease: "back.out(2)" }, t);
        tl.to(e, { opacity: 0, scale: 0.2, rotation: 90, duration: off, ease: "power1.in" }, t + on + ACESA);
        t += passo;
      } while (t + on + ACESA + off <= fim);
    }
  };
})();
