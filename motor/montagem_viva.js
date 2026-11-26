// Montagem viva (aba Preview · Ajuste fino, Amanda 2026-11-12): toca a composição do vídeo (composicao/index.html)
// direto no navegador, sem render. O servidor injeta este arquivo quando a composição é pedida com ?viva=1.
// O vídeo base (aroll_comp, que já tem as imagens montadas) é o relógio: a cada quadro, os clipes (.clip, com
// data-start/data-duration) aparecem ou somem e a linha do tempo do GSAP (window.__timelines.main) vai pro mesmo ponto.
// Conversa com a página de cima por postMessage: {viva:"play"|"pause"|"seek", t} -> responde {viva:"t", t, dur, parado}.
(function () {
  const W = 1080, H = 1920;
  function iniciar() {
    const root = document.getElementById("root");
    const v = document.getElementById("aroll");
    if (!root || !v) return;
    if (/[?&]leve=1/.test(location.search)) {
      const s = v.getAttribute("src") || "";
      if (s.indexOf("_leve") < 0 && s.indexOf("aroll_comp.mp4") >= 0) {
        v.setAttribute("src", s.replace("aroll_comp.mp4", "aroll_comp_leve.mp4"));
        // sem a versão leve (ainda não feita), volta pro vídeo cheio: nunca fica preto
        v.addEventListener("error", () => v.setAttribute("src", s), { once: true });
      }
    }
    document.documentElement.style.cssText = "margin:0;height:100%;background:#000;overflow:hidden";
    // REGRA (Amanda, 2026-11-14: "o que o usuário vê no preview não pode ser diferente do padrão"): este arquivo só mexe
    // em tamanho, posição, relógio e o que aparece quando — NUNCA no visual (fonte, cor, sombra, filtro). O visual vem só
    // da composição (gerar.py / gerar_layouts.py). O testar.py confere a lista do que este arquivo pode mudar.
    // letra no mesmo peso do vídeo final (Amanda, 2026-11-14: "a fonte mudou a grossura, no padrão é 400"): o Chrome do Mac
    // engrossa texto claro em fundo escuro (suavização "subpixel"); o render do vídeo não. Antialiased = igual ao vídeo.
    document.body.style.cssText = "margin:0;height:100%;background:#000;overflow:hidden;-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale";
    root.style.width = W + "px"; root.style.height = H + "px";
    root.style.position = "absolute"; root.style.left = "0"; root.style.top = "0"; root.style.transformOrigin = "0 0";
    // "Ver como no Instagram" (2026-11-14): o quadro continua 9:16 e a página corta as laterais e põe a barra embaixo
    // (video.html, clip-path), então o vídeo aqui sempre cabe inteiro no quadro; a mensagem "cobrir" fica só por compatibilidade
    let cobrir = false;
    const escala = () => { const k = Math.min(innerWidth / W, innerHeight / H); root.style.transform = `scale(${k})`;
      root.style.left = (innerWidth - W * k) / 2 + "px"; root.style.top = (innerHeight - H * k) / 2 + "px"; };
    addEventListener("resize", escala); escala();
    const clips = [...document.querySelectorAll(".clip")].map(el => ({ el, a: +el.dataset.start || 0, d: +el.dataset.duration || 0 }));
    // a linha do tempo é procurada a cada quadro: nos padrões sem layouts ela só é registrada depois que a fonte carrega
    // (C0286 basico, 2026-11-14: legenda e fotos ficavam paradas no começo)
    let ultimo = -1, tlVisto = null;
    function quadro() {
      const t = v.currentTime || 0;
      const tl = (window.__timelines || {}).main;
      if (tl !== tlVisto) { tlVisto = tl; ultimo = -1; }
      if (Math.abs(t - ultimo) > 1e-4) {
        for (const c of clips) { const on = t >= c.a && t < c.a + c.d; if (c.on !== on) { c.on = on; c.el.style.visibility = on ? "visible" : "hidden"; } }
        if (tl) tl.seek(t, false);
        ultimo = t;
      }
      cruAcompanha();
      parent.postMessage({ viva: "t", t, dur: v.duration || +root.dataset.duration || 0, parado: v.paused }, "*");
      requestAnimationFrame(quadro);
    }
    addEventListener("message", e => {
      const m = e.data || {};
      if (m.viva === "play") v.play().catch(() => {});
      else if (m.viva === "pause") v.pause();
      else if (m.viva === "seek" && isFinite(m.t)) v.currentTime = Math.max(0, m.t);
      else if (m.viva === "alternar") v.paused ? v.play().catch(() => {}) : v.pause();
      else if (m.viva === "cobrir") { cobrir = !!m.v; escala(); }
      else if (m.viva === "zoom") zoomAoVivo(m);
    });
    // ZOOM NA HORA (Amanda, 2026-11-18): a página manda o zoom que ela escolheu e ainda não está no vídeo.
    //  "cru": momento sem imagem — o vídeo dela sem nada por cima (assets/aroll.mp4) aparece no lugar da câmera, ampliado
    //         em volta do rosto, embaixo da legenda e dos textos (a legenda continua igual);
    //  "escala": momento com imagem (estilos com layouts) — a montagem ganha a diferença entre o zoom novo e o de antes;
    //  "nada": volta como está. Só tamanho, posição e o que aparece (a regra deste arquivo).
    const cam = v.closest(".cam") || v.parentNode;
    let cru = null, cruV = null;
    function zoomAoVivo(m) {
      const ori = (m.ox * 100).toFixed(2) + "% " + (m.oy * 100).toFixed(2) + "%";
      if (m.modo === "cru") {
        if (!cru) {
          cru = cam.cloneNode(false); cru.removeAttribute("id"); cru.className = cam.className;
          cruV = document.createElement("video"); cruV.muted = true; cruV.playsInline = true; cruV.setAttribute("preload", "auto");
          cruV.setAttribute("src", "assets/aroll.mp4"); cru.appendChild(cruV); cam.parentNode.insertBefore(cru, cam.nextSibling);
        }
        cru.style.visibility = "visible"; cru.style.transformOrigin = ori; cru.style.transform = "scale(" + m.s + ")";
        if (Math.abs((cruV.currentTime || 0) - v.currentTime) > 0.12) cruV.currentTime = v.currentTime;
        v.style.transform = ""; return;
      }
      if (cru) cru.style.visibility = "hidden";
      if (m.modo === "escala") { v.style.transformOrigin = ori; v.style.transform = "scale(" + m.s + ")"; }
      else v.style.transform = "";
    }
    function cruAcompanha() {
      if (!cru || cru.style.visibility !== "visible") return;
      if (Math.abs((cruV.currentTime || 0) - v.currentTime) > 0.12) cruV.currentTime = v.currentTime;
      if (v.paused !== cruV.paused) v.paused ? cruV.pause() : cruV.play().catch(() => {});
    }
    v.addEventListener("click", () => v.paused ? v.play() : v.pause());
    requestAnimationFrame(quadro);
  }
  if (document.readyState === "loading") addEventListener("DOMContentLoaded", iniciar); else iniciar();
})();
