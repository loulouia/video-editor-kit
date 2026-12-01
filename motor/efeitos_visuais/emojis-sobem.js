/* Emojis subindo (efeito de exemplo, 2026-11-30): 7 emojis sobem em ondas, balançando, e somem.
   Posições e tempos fixos (sem sorteio), pra prévia e vídeo saírem iguais. params: emoji */
window.EFEITOS["emojis-sobem"] = function (el, p, inicio, duracao, tl) {
  // o tamanho pelo lugar que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede: no vídeo o clip
  // ainda está escondido quando o efeito é montado (media 0 e o efeito saía do tamanho errado; 2026-11-30)
  var w = parseFloat(el.style.width) / 100 * 1080 || 900, h = parseFloat(el.style.height) / 100 * 1920 || 400;
  var emo = p.emoji || "🔥";
  var X = [12, 30, 50, 70, 86, 40, 62], T = [0, 0.18, 0.08, 0.26, 0.12, 0.42, 0.34], S = [1, 0.8, 1.2, 0.9, 1.05, 0.75, 0.95];
  var sobe = Math.min(1.6, Math.max(0.8, duracao - 0.3));
  for (var k = 0; k < X.length; k++) {
    var e = document.createElement("div");
    e.textContent = emo;
    e.style.cssText = "position:absolute;bottom:0;left:" + X[k] + "%;font-size:" + Math.round(Math.min(110, h * 0.28) * S[k]) +
      "px;line-height:1;transform-origin:50% 50%;opacity:0;margin-left:-0.5em;";
    el.appendChild(e);
    var a = inicio + T[k] * Math.min(1, duracao / 1.5);
    tl.set(e, { opacity: 0, y: 0, x: 0, scale: 0.5 }, Math.max(0, inicio - 0.001));
    tl.to(e, { opacity: 1, scale: 1, duration: 0.2, ease: "back.out(2)" }, a);
    tl.to(e, { y: -h * 0.85, duration: sobe, ease: "power1.out" }, a);
    tl.to(e, { x: (k % 2 ? 18 : -18), duration: sobe / 2, ease: "sine.inOut", yoyo: true, repeat: 1 }, a);
    tl.to(e, { opacity: 0, duration: 0.3, ease: "power1.in" }, Math.min(a + sobe - 0.3, inicio + duracao - 0.3));
  }
};
