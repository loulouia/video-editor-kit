/* Texto que surge (efeito de exemplo, 2026-11-30): a frase entra grande com um pulo, balança de leve e sai subindo.
   Só tweens na `tl` (determinístico), só opacity/transform nos filhos (o clip é do HyperFrames). params: texto, cor */
window.EFEITOS["texto-surge"] = function (el, p, inicio, duracao, tl) {
  // o tamanho pelo lugar que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede: no vídeo o clip
  // ainda está escondido quando o efeito é montado (media 0 e o efeito saía do tamanho errado; 2026-11-30)
  var w = parseFloat(el.style.width) / 100 * 1080 || 900, h = parseFloat(el.style.height) / 100 * 1920 || 400;
  var t = document.createElement("div");
  t.textContent = p.texto || "";
  var n = Math.max(4, (p.texto || "").length);
  var fs = Math.max(48, Math.min(h * 0.55, (w * 1.7) / n, 150));
  t.style.cssText = "position:absolute;left:0;right:0;bottom:6%;text-align:center;line-height:1.05;font-size:" + fs + "px;" +
    "color:" + (p.cor || "#fff") + ";text-shadow:0 6px 22px rgba(0,0,0,.45);text-transform:uppercase;opacity:0;";
  el.appendChild(t);
  var fim = inicio + duracao;
  tl.set(t, { opacity: 0, scale: 0.4, y: 40, rotation: 0 }, Math.max(0, inicio - 0.001));
  tl.to(t, { opacity: 1, scale: 1, y: 0, duration: 0.45, ease: "back.out(2.2)" }, inicio);
  if (duracao > 1.4) tl.to(t, { rotation: -2, duration: 0.5, ease: "sine.inOut", yoyo: true, repeat: 1 }, inicio + 0.5);
  tl.to(t, { opacity: 0, y: -30, duration: 0.3, ease: "power2.in" }, Math.max(inicio + 0.5, fim - 0.32));
};
