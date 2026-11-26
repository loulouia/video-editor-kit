/* Player das mídias (Amanda, 2026-11-11): abre na TELA INTEIRA, por cima de tudo — inclusive quando o painel de mídias
   está embutido na página do vídeo (o painel chama o player da página de cima, parent.MidiaPlayer).
   - fundo escuro uniforme com leve desfoque (sem degradê); vídeo no meio, cantos arredondados;
   - fechar: "×" num círculo branco FORA do vídeo, no canto de cima à direita; também clicando fora ou com Esc;
   - formato certo: Shorts/vídeo em pé aparece em pé, o resto deitado (16:9);
   - embaixo: título, de onde vem, "começa no trecho que eu sugeri" e o botão "Escolher este";
   - setas ‹ › (e as setas do teclado) passam pelas opções do mesmo lugar sem fechar.
   - O TRECHO DELA (Amanda, 2026-11-23: "quando a mídia é um vídeo, como faço para selecionar qual parte do vídeo eu quero
     incluir?" → "Escolher no player"): com `trecho: (j, segundos) => {...}`, embaixo do vídeo "Usar a partir daqui" (pega
     onde o vídeo está: YouTube e TikTok contam o tempo pela página) e um campo m:ss (Instagram não conta: só o campo). O
     ponto dela fica em `inicio_dela` na opção; o motor/midias_trecho.py baixa aquele pedaço.
   Uso: MidiaPlayer.abrir({lugar: "M1 · 7,3–11,8 s", fala, opcoes: [{titulo, fonte, link, trecho|inicio, inicio_dela, vertical}],
                           k: índice da que abre, escolhida: índice ou null, escolher: (j) => {...}, trecho: (j, s) => {...}}) */
(function () {
  if (window.MidiaPlayer) return;
  const css = `
.mp-fundo{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;padding:28px;
  background:rgba(15,14,13,.82);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);opacity:0;transition:opacity .22s ease}
.mp-fundo.on{opacity:1}
.mp-caixa{position:relative;display:flex;flex-direction:column;align-items:center;gap:14px;max-width:100%;transform:translateY(10px) scale(.98);transition:transform .28s cubic-bezier(.2,.8,.2,1)}
.mp-fundo.on .mp-caixa{transform:none}
.mp-video{position:relative;border-radius:22px;overflow:hidden;background:#000;box-shadow:0 30px 80px rgba(0,0,0,.45)}
.mp-video iframe{display:block;width:100%;height:100%;border:0}
.mp-video.deitado{width:min(960px,calc(100vw - 180px),calc((100vh - 230px) * 16 / 9));aspect-ratio:16/9}
.mp-video.empe{height:min(78vh,calc(100vh - 230px));aspect-ratio:9/16}
.mp-x{position:absolute;top:-18px;right:-60px;width:44px;height:44px;border-radius:50%;border:0;background:#fff;color:#111;
  font-size:24px;line-height:44px;text-align:center;cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.3);padding:0}
.mp-x:hover{transform:scale(1.06)}
.mp-seta{position:absolute;top:50%;transform:translateY(-50%);width:46px;height:46px;border-radius:50%;border:1px solid rgba(255,255,255,.35);
  background:rgba(255,255,255,.12);color:#fff;font-size:26px;line-height:42px;cursor:pointer;padding:0}
.mp-seta:hover{background:rgba(255,255,255,.25)}.mp-seta[disabled]{opacity:.25;cursor:default}
.mp-ant{left:-66px}.mp-prox{right:-66px}
.mp-info{display:flex;align-items:center;gap:18px;color:#fff;max-width:min(960px,100vw - 60px);width:100%;justify-content:space-between;font-family:inherit}
.mp-txt{min-width:0}.mp-t{font-size:16px;font-weight:600;line-height:1.3}.mp-f{font-size:13px;opacity:.7;margin-top:3px}
.mp-tr{display:inline-block;margin-top:6px;font-size:12px;background:rgba(255,255,255,.14);border-radius:999px;padding:3px 10px}
.mp-esc{flex:none;border:0;border-radius:999px;padding:12px 22px;font:inherit;font-weight:600;font-size:15px;cursor:pointer;background:#fff;color:#111}
.mp-esc.ja{background:#c8f169;color:#1d2a00;cursor:default}
.mp-n{font-size:12px;opacity:.6;letter-spacing:.06em;text-transform:uppercase}
.mp-trecho{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:8px;font-size:13px}
.mp-trecho input{width:64px;border:1px solid rgba(255,255,255,.4);background:rgba(255,255,255,.1);color:#fff;border-radius:999px;padding:6px 10px;font:inherit;text-align:center}
.mp-trecho button{border:1px solid rgba(255,255,255,.55);background:transparent;color:#fff;border-radius:999px;padding:6px 12px;font:inherit;font-size:13px;cursor:pointer}
.mp-trecho button.mp-agora{background:#fff;color:#111;border-color:#fff}
.mp-trecho .mp-seu{background:#c8f169;color:#1d2a00;border-radius:999px;padding:3px 10px;font-size:12px}
@media(max-width:760px){.mp-x{right:0;top:-56px}.mp-ant{left:4px}.mp-prox{right:4px}.mp-video.deitado{width:calc(100vw - 40px)}}`;
  let st = null, el = null, cfg = null, k = 0;
  const ytId = u => ((u || '').match(/(?:youtu\.be\/|v=|shorts\/)([\w-]{11})/) || [])[1];
  // "1:58", "a partir de 1:58", "1:02:05" ou um número (o trecho guardado vinha como "a partir de 1:58" e o player começava
  // do 0:00: 2026-11-23)
  const segs = t => { if (t == null || t === '') return 0; if (typeof t === 'number') return Math.round(t);
    const m = String(t).match(/(\d+):(\d{1,2})(?::(\d{1,2}))?/);
    if (!m) return Math.round(Number(String(t).replace(',', '.')) || 0);
    return m[3] != null ? (+m[1]) * 3600 + (+m[2]) * 60 + (+m[3]) : (+m[1]) * 60 + (+m[2]); };
  const mmss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
  // onde o vídeo está agora: o YouTube (enablejsapi) e o TikTok (player v1) mandam o tempo pra página; o Instagram não
  let AGORA = null;
  addEventListener('message', e => {
    let d = e.data; try { if (typeof d === 'string') d = JSON.parse(d); } catch (x) { return; }
    if (!d || typeof d !== 'object') return;
    if (/youtube\.com$/.test(new URL(e.origin || 'http://x').hostname) && d.info && typeof d.info.currentTime === 'number') AGORA = d.info.currentTime;
    if (d['x-tiktok-player'] && d.type === 'onCurrentTime' && d.value && typeof d.value.currentTime === 'number') AGORA = d.value.currentTime;
  });
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  // YouTube e Instagram (reels) tocam no mesmo player (Amanda, 2026-11-11: mídias de várias redes). TikTok não: o embed dele
  // dá "Server error" aberto de dentro do painel (testado 2026-11-11) — no TikTok fica o "abrir original" do cartão
  const ttId = u => ((u || '').match(/tiktok\.com\/@[\w.-]+\/video\/(\d+)/) || [])[1];
  const igId = u => ((u || '').match(/instagram\.com\/(?:[\w.]+\/)?(?:reel|reels|p)\/([\w-]+)/) || [])[1];
  const tocavel = o => o && (ytId(o.link) || ((o.tipo === 'video' || o.tipo === 'youtube') && igId(o.link)));
  const videos = () => (cfg.opcoes || []).map((o, j) => ({o, j})).filter(x => tocavel(x.o));
  function desenhar() {
    const vs = videos(), pos = vs.findIndex(x => x.j === k), {o} = vs[pos];
    const id = ytId(o.link), [a, b] = String(o.trecho || '').split(/[–-]/);
    const ini = o.inicio_dela != null ? o.inicio_dela : (o.trecho ? segs(a) : segs(o.inicio)), fim = o.inicio_dela == null && o.trecho && b ? segs(b) : null;
    AGORA = null;
    const conta = !!(id || ttId(o.link));      // YouTube e TikTok contam o tempo; o Instagram, não
    const empe = o.vertical || /shorts\//.test(o.link) || !id;
    const ja = cfg.escolhida === k || (cfg.escolhidas || []).includes(k);   // várias escolhidas: todas mostram "✓ Escolhido"
    el.innerHTML = `<div class="mp-caixa" role="dialog" aria-label="Ver o vídeo">
      <div class="mp-video ${empe ? 'empe' : 'deitado'}">
        <iframe src="${id ? `https://www.youtube.com/embed/${id}?autoplay=1&rel=0&enablejsapi=1&origin=${encodeURIComponent(location.origin)}&start=${ini}${fim ? '&end=' + fim : ''}`
          : ttId(o.link) ? `https://www.tiktok.com/player/v1/${ttId(o.link)}?autoplay=1&rel=0` : `https://www.instagram.com/reel/${igId(o.link)}/embed/`}" allow="autoplay; encrypted-media; fullscreen" allowfullscreen></iframe></div>
      <button class="mp-x" title="fechar (Esc)" aria-label="fechar">×</button>
      ${vs.length > 1 ? `<button class="mp-seta mp-ant" ${pos ? '' : 'disabled'} aria-label="vídeo anterior">‹</button>
        <button class="mp-seta mp-prox" ${pos < vs.length - 1 ? '' : 'disabled'} aria-label="próximo vídeo">›</button>` : ''}
      <div class="mp-info"><div class="mp-txt">
        <div class="mp-n">${esc(cfg.lugar || '')}${vs.length > 1 ? ` · vídeo ${pos + 1} de ${vs.length}` : ''}</div>
        <div class="mp-t">${esc(o.titulo)}</div>${o.fonte ? `<div class="mp-f">${esc(o.fonte)}</div>` : ''}
        ${o.inicio_dela != null ? '' : ini ? `<span class="mp-tr">começa no trecho que eu sugeri (${mmss(ini)})</span>` : ''}
        ${cfg.trecho ? `<div class="mp-trecho">${o.inicio_dela != null ? `<span class="mp-seu">o seu trecho: a partir de ${mmss(o.inicio_dela)}</span>` : '<span>o trecho:</span>'}
          ${conta ? '<button class="mp-agora" title="pause o vídeo no ponto que você quer e clique">Usar a partir daqui</button>' : ''}
          <span>a partir de</span><input class="mp-tin" value="${mmss(ini)}" aria-label="a partir de (minuto:segundo)"><button class="mp-tok">Usar este ponto</button></div>` : ''}</div>
        ${cfg.escolher ? (ja ? `<span class="mp-esc ja" aria-label="este é o escolhido">✓ Escolhido</span>`
                                 : `<button class="mp-esc">Escolher este</button>`) : ''}</div></div>`;
    el.querySelector('.mp-x').onclick = fechar;
    const ir = d => { const n = vs[pos + d]; if (n) { k = n.j; desenhar(); } };
    if (el.querySelector('.mp-ant')) { el.querySelector('.mp-ant').onclick = () => ir(-1); el.querySelector('.mp-prox').onclick = () => ir(1); }
    const be = el.querySelector('.mp-esc');
    if (be && be.tagName === 'BUTTON') be.onclick = () => { cfg.escolher(k); cfg.escolhida = k; if (cfg.escolhidas && !cfg.escolhidas.includes(k)) cfg.escolhidas.push(k); desenhar(); };   // só escolhe, nunca desmarca
    el._ir = ir;
    const fr = el.querySelector('iframe');
    if (fr && id) fr.addEventListener('load', () => {     // o YouTube só conta o tempo depois de "ouvir"
      const ouvir = () => { try { fr.contentWindow.postMessage(JSON.stringify({event: 'listening', id: 1, channel: 'widget'}), '*'); } catch (x) {} };
      ouvir(); setTimeout(ouvir, 800);
    });
    const usar = s => { if (!(s >= 0)) return; cfg.trecho(k, Math.round(s)); o.inicio_dela = Math.round(s); desenhar(); };
    const bA = el.querySelector('.mp-agora'), bO = el.querySelector('.mp-tok'), inp = el.querySelector('.mp-tin');
    if (bA) bA.onclick = () => { if (AGORA == null) { bA.textContent = 'dê play e pause no ponto'; return; } usar(AGORA); };      // o tempo do vídeo original (o start não zera a conta)
    if (bO) bO.onclick = () => usar(segs(inp.value));
    if (inp) inp.onkeydown = e => { e.stopPropagation(); if (e.key === 'Enter') usar(segs(inp.value)); };
  }
  function tecla(e) { if (!el) return; if (e.target && e.target.tagName === 'INPUT' && e.key !== 'Escape') return;   // digitando o minuto: as setas não trocam de vídeo
    if (e.key === 'Escape') fechar(); if (e.key === 'ArrowRight') el._ir(1); if (e.key === 'ArrowLeft') el._ir(-1); }
  function fechar() {
    if (!el) return; const f = el; el = null; f.classList.remove('on');
    removeEventListener('keydown', tecla, true); setTimeout(() => f.remove(), 220);
    document.documentElement.style.overflow = '';
    if (cfg && cfg.aoFechar) cfg.aoFechar();
  }
  window.MidiaPlayer = {
    abrir(c) {
      if (!st) { st = document.createElement('style'); st.textContent = css; document.head.appendChild(st); }
      if (el) fechar();
      cfg = c; k = c.k || 0;
      el = document.createElement('div'); el.className = 'mp-fundo';
      el.addEventListener('click', e => { if (e.target === el) fechar(); });
      document.body.appendChild(el); desenhar();
      addEventListener('keydown', tecla, true);
      document.documentElement.style.overflow = 'hidden';
      requestAnimationFrame(() => el && el.classList.add('on'));
    },
    fechar, aberto: () => !!el, tocavel
  };
})();
