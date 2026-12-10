/* Texto que surge (camada "acima"; 2026-11-30). A frase entra grande com um pulo acima da cabeça, balança de leve e
   sai subindo. params: texto (vem do começo da fala), cor. Contrato: motor/efeitos_visuais/CONTRATO.md.
   O que se ajusta mora aqui no topo: */
(function () {
  var ENTRA = 0.45;             // s: a entrada com o pulo
  var PULO = "back.out(2.2)";   // a curva do pulo
  var BALANCA = 2;              // graus: o balanço (1 s, a partir de 0,5 s), só quando termina antes da saída
  var SAI = 0.32;               // s: a saída subindo
  var TAM_MIN = 48, TAM_MAX = 150;   // px: o tamanho da letra fica entre estes (pela caixa que o editor dá)
  var SOMBRA = "0 6px 22px rgba(0,0,0,.45)";

  window.EFEITOS["texto-surge"] = function (el, p, inicio, duracao, tl) {
    // o tamanho pelo lugar que o editor dá (% da tela de 1080×1920), nunca pelo que o navegador mede: no vídeo o clip
    // ainda está escondido quando o efeito é montado (media 0 e o efeito saía do tamanho errado; 2026-11-30)
    var w = parseFloat(el.style.width) / 100 * 1080 || 900, h = parseFloat(el.style.height) / 100 * 1920 || 400;
    var t = document.createElement("div");
    t.textContent = p.texto || "";
    var n = Math.max(4, (p.texto || "").length);
    var fs = Math.max(TAM_MIN, Math.min(h * 0.55, (w * 1.7) / n, TAM_MAX));
    t.style.cssText = "position:absolute;left:0;right:0;bottom:6%;text-align:center;line-height:1.05;font-size:" + fs + "px;" +
      "color:" + (p.cor || "#fff") + ";text-shadow:" + SOMBRA + ";text-transform:uppercase;opacity:0;";
    el.appendChild(t);
    // em quadro curto a entrada e a saída encolhem, e a saída termina no corte
    var fim = inicio + duracao, entra = Math.min(ENTRA, duracao * 0.45), sai = Math.min(SAI, duracao * 0.35);
    tl.set(t, { opacity: 0, scale: 0.4, y: 40, rotation: 0 }, Math.max(0, inicio - 0.001));
    tl.to(t, { opacity: 1, scale: 1, y: 0, duration: entra, ease: PULO }, inicio);
    if (inicio + 1.5 <= fim - sai) tl.to(t, { rotation: -BALANCA, duration: 0.5, ease: "sine.inOut", yoyo: true, repeat: 1 }, inicio + 0.5);
    tl.to(t, { opacity: 0, y: -30, duration: sai, ease: "power2.in" }, Math.max(inicio + entra, fim - sai));
  };
})();
