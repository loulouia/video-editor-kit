/* Brilhos (efeito de exemplo, 2026-11-30): estrelinhas de 4 pontas (desenhadas, sem emoji) piscam e giram acima da
   cabeça. Tempos fixos, só tweens na `tl`. params: cor */
window.EFEITOS["brilhos"] = function (el, p, inicio, duracao, tl) {
  // o tamanho pelo lugar que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede: no vídeo o clip
  // ainda está escondido quando o efeito é montado (media 0 e o efeito saía do tamanho errado; 2026-11-30)
  var w = parseFloat(el.style.width) / 100 * 1080 || 900, h = parseFloat(el.style.height) / 100 * 1920 || 400;
  var cor = p.cor || "#fff";
  var X = [14, 34, 52, 72, 88, 24, 62, 80], Y = [60, 30, 70, 25, 55, 80, 45, 85], S = [1, 0.7, 1.2, 0.8, 1, 0.6, 0.9, 0.7];
  for (var k = 0; k < X.length; k++) {
    var tam = Math.round(Math.min(90, h * 0.22) * S[k]);
    var e = document.createElement("div");
    e.innerHTML = '<svg viewBox="0 0 100 100" width="' + tam + '" height="' + tam + '"><path d="M50 0 C54 38 62 46 100 50 ' +
      'C62 54 54 62 50 100 C46 62 38 54 0 50 C38 46 46 38 50 0Z" fill="' + cor + '"/></svg>';
    e.style.cssText = "position:absolute;left:" + X[k] + "%;top:" + Y[k] + "%;width:" + tam + "px;height:" + tam + "px;" +
      "margin:-" + tam / 2 + "px 0 0 -" + tam / 2 + "px;opacity:0;filter:drop-shadow(0 0 12px " + cor + ");";
    el.appendChild(e);
    tl.set(e, { opacity: 0, scale: 0, rotation: 0 }, Math.max(0, inicio - 0.001));
    // quadro curto (0,3 s) também pisca: cada estrela pisca pelo menos uma vez, no tempo que o quadro tem
    var on = Math.min(0.25, duracao * 0.35), off = Math.min(0.3, duracao * 0.4), passo = Math.max(0.88, on + off + 0.2);
    var t = inicio + (k * 0.07) % Math.max(0.02, duracao * 0.25);
    do {
      tl.to(e, { opacity: 1, scale: 1, rotation: 45, duration: on, ease: "back.out(2)" }, t);
      tl.to(e, { opacity: 0, scale: 0.2, rotation: 90, duration: off, ease: "power1.in" }, t + on + 0.03);
      t += passo;
    } while (t + on + off < inicio + duracao);
  }
};
