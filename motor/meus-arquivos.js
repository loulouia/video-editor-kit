// "Ver meus arquivos" (Amanda, 2026-12-12: "um botão tipo ver meus vídeos salvos ... e daí dá pra excluir também"):
// a pasta da marca com as fotos e vídeos que ela já mandou pelo "+" (motor/meus_arquivos.py), os mais usados primeiro.
// Clicar num arquivo usa ele naquele momento (pelo mesmo caminho do "+"); "Tirar da minha pasta" pergunta antes e nunca
// tira de um vídeo em que ela já usou. Carregado por /meus-arquivos.js no video.html (o midias.html abre a janela na
// página de cima, como o player).
//   MeusArquivos.abrir(slug, {titulo: '0:12 – 0:15 do seu vídeo', usar: async item => true /* fechou */});
//   MeusArquivos.abrir(slug, {so: 'imagem', usar: …})   // só as fotos (o campo de imagem dos efeitos)
//   MeusArquivos.enviar(url, item[, cabecalhos]) -> fetch com o arquivo da pasta (o servidor lê da pasta; nada sai do computador)
(function () {
  const css = `
  .ma-fundo{position:fixed;inset:0;z-index:9990;display:flex;align-items:center;justify-content:center;padding:24px;
    background:rgba(241,240,237,.6);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);animation:maFundo .25s ease both}
  .ma-card{width:min(860px,100%);max-height:calc(100vh - 48px);display:flex;flex-direction:column;background:#fff;border-radius:26px;
    box-shadow:0 40px 100px -30px rgba(0,0,0,.45),0 0 0 1px rgba(20,18,15,.06);animation:maIn .5s cubic-bezier(.2,.8,.2,1) both;
    font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Inter','Helvetica Neue',Arial,sans-serif;color:#141414}
  .ma-topo{display:flex;align-items:flex-start;gap:16px;padding:26px 28px 14px}
  .ma-topo h3{font-family:'Playfair Display',Georgia,'Times New Roman',serif;font-weight:500;font-size:26px;line-height:1.15;margin:0}
  .ma-topo p{margin:6px 0 0;font-size:13px;line-height:1.45;color:#6c6964}
  .ma-x{margin-left:auto;flex:none;width:36px;height:36px;border-radius:50%;border:1px solid rgba(20,18,15,.12);background:#fff;font-size:18px;cursor:pointer}
  .ma-grade{overflow:auto;padding:6px 28px 28px;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:14px}
  .ma-it{position:relative;border:1px solid rgba(20,18,15,.1);border-radius:16px;overflow:hidden;background:#faf9f7;cursor:pointer;
    transition:transform .15s,box-shadow .15s}
  .ma-it:hover{transform:translateY(-2px);box-shadow:0 14px 30px -16px rgba(0,0,0,.45)}
  .ma-th{position:relative;aspect-ratio:9/12;background:#e9e6e0 center/cover no-repeat}
  .ma-th video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
  .ma-v{position:absolute;left:8px;top:8px;background:rgba(20,18,15,.72);color:#fff;font-size:11px;font-weight:600;padding:3px 8px;border-radius:999px}
  .ma-usar{position:absolute;inset:auto 8px 8px 8px;opacity:0;transition:opacity .15s;border:0;border-radius:999px;padding:9px 0;
    background:#141414;color:#fff;font:600 13px inherit;font-family:inherit;cursor:pointer}
  .ma-it:hover .ma-usar{opacity:1}
  .ma-meta{padding:9px 11px 11px;font-size:12px;line-height:1.35}
  .ma-meta b{display:block;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .ma-meta span{color:#8a8680}
  .ma-tirar{display:block;margin-top:6px;border:0;background:none;padding:0;color:#b0303c;font:500 12px inherit;font-family:inherit;cursor:pointer}
  .ma-tirar:hover{text-decoration:underline}
  .ma-vazio{grid-column:1/-1;text-align:center;padding:40px 10px 30px;color:#6c6964;font-size:14px;line-height:1.5}
  .ma-it.usando{pointer-events:none;opacity:.6}
  .ma-sai{animation:maSai .2s ease both}
  @keyframes maFundo{from{opacity:0}to{opacity:1}}
  @keyframes maIn{0%{opacity:0;filter:blur(10px);transform:translateY(16px) scale(.97)}100%{opacity:1;filter:none;transform:none}}
  @keyframes maSai{to{opacity:0;filter:blur(6px)}}`;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const url = (marca, rel) => `/meus-arquivos/${encodeURIComponent(marca)}/${rel.split('/').map(encodeURIComponent).join('/')}`;
  let estilo = null;

  async function abrir(slug, op) {
    op = op || {};
    if (!estilo) { estilo = document.createElement('style'); estilo.textContent = css; document.head.appendChild(estilo); }
    const fundo = document.createElement('div'); fundo.className = 'ma-fundo';
    fundo.innerHTML = `<div class="ma-card" role="dialog" aria-label="Meus arquivos"><div class="ma-topo"><div><h3>Meus arquivos</h3>
      <p>As fotos e vídeos que você já mandou pelo “+”, guardados na sua marca${op.titulo ? `. Clique num pra usar em <b>${esc(op.titulo)}</b>` : ''}</p></div>
      <button class="ma-x" aria-label="fechar">✕</button></div><div class="ma-grade"><div class="ma-vazio">abrindo a sua pasta…</div></div></div>`;
    document.body.appendChild(fundo);
    const fechar = () => { fundo.classList.add('ma-sai'); setTimeout(() => fundo.remove(), 200); document.removeEventListener('keydown', tecla); };
    const tecla = e => { if (e.key === 'Escape' && !document.querySelector('.jn-fundo')) fechar(); };   // o Esc da pergunta só fecha a pergunta
    document.addEventListener('keydown', tecla);
    fundo.onclick = e => { if (e.target === fundo) fechar(); };
    fundo.querySelector('.ma-x').onclick = fechar;
    const grade = fundo.querySelector('.ma-grade'), info = fundo.querySelector('.ma-topo p'), base = info.innerHTML;

    async function desenhar() {
      const r = await fetch(`/api/projeto/${slug}/meus-arquivos`, {cache: 'no-store'}).then(x => x.json()).catch(() => ({error: 'sem conexão'}));
      if (r.error) { grade.innerHTML = `<div class="ma-vazio">Não consegui abrir a sua pasta (${esc(r.error)}).</div>`; return; }
      if (op.so) r.itens = r.itens.filter(it => it.tipo === op.so);
      if (!r.itens.length) {
        grade.innerHTML = op.so === 'imagem'
          ? `<div class="ma-vazio">Ainda não tem nenhuma foto na sua pasta.<br>Toda foto que você carregar aqui ou mandar pelo <b>+ Mandar foto ou vídeo seu</b> fica guardada pros próximos vídeos.</div>`
          : `<div class="ma-vazio">A sua pasta ainda está vazia.<br>Toda foto ou vídeo que você mandar pelo <b>+ Mandar foto ou vídeo seu</b> fica guardado aqui pros próximos vídeos.</div>`;
        return;
      }
      info.innerHTML = base + ` · ${r.itens.length} ${op.so === 'imagem' ? (r.itens.length === 1 ? 'foto' : 'fotos') : (r.itens.length === 1 ? 'arquivo' : 'arquivos')}, a pasta ocupa ${r.tamanho_mb >= 1000 ? (r.tamanho_mb / 1000).toFixed(1).replace('.', ',') + ' GB' : Math.max(1, Math.round(r.tamanho_mb)) + ' MB'}.`;
      grade.innerHTML = r.itens.map((it, k) => `<div class="ma-it" data-k="${k}" title="${esc(it.titulo)}">
          <div class="ma-th" style="${it.miniatura ? `background-image:url('${url(r.marca, it.miniatura)}')` : ''}">${it.tipo === 'video' ? '<span class="ma-v">▶ vídeo</span>' : ''}
            ${op.usar ? '<button class="ma-usar">Usar aqui</button>' : ''}</div>
          <div class="ma-meta"><b>${esc(it.titulo)}</b><span>${(it.usos || 0) > 1 ? `usado em ${it.usos} vídeos` : 'usado em 1 vídeo'}</span>
            <button class="ma-tirar">Tirar da minha pasta</button></div></div>`).join('');
      grade.querySelectorAll('.ma-it').forEach(el => {
        const it = r.itens[+el.dataset.k], th = el.querySelector('.ma-th');
        if (it.tipo === 'video') {      // passar o mouse toca o vídeo (mudo), pra ela reconhecer o B-roll
          el.onmouseenter = () => { if (th.querySelector('video')) return; const v = document.createElement('video');
            v.src = url(r.marca, it.arquivo); v.muted = true; v.loop = true; v.playsInline = true; v.onerror = () => v.remove();
            th.insertBefore(v, th.firstChild); v.play().catch(() => {}); };
          el.onmouseleave = () => { const v = th.querySelector('video'); if (v) v.remove(); };
        }
        el.querySelector('.ma-tirar').onclick = async e => {
          e.stopPropagation();
          const ok = await (window.confirmar ? confirmar('Tirar da sua pasta?', {texto: `“${it.titulo}” sai da pasta da sua marca. Nos vídeos em que você já usou, ele continua.`, ok: 'Tirar da pasta', perigo: true}) : Promise.resolve(false));
          if (!ok) return;
          const t = await fetch(`/api/projeto/${slug}/meus-arquivos/tirar`, {method: 'POST', body: JSON.stringify({arquivo: it.arquivo})}).then(x => x.json()).catch(() => ({error: 'sem conexão'}));
          if (t.error && window.avisar) avisar('Não consegui tirar da pasta', {texto: t.error});
          desenhar();
        };
        if (op.usar) el.onclick = async () => {
          el.classList.add('usando'); const b = el.querySelector('.ma-usar'); if (b) b.textContent = 'pondo no vídeo…';
          let fecha = false; try { fecha = await op.usar(it); } catch (e) { fecha = false; }
          if (fecha) fechar(); else { el.classList.remove('usando'); if (b) b.textContent = 'Usar aqui'; }
        };
      });
    }
    desenhar();
  }

  // o arquivo da pasta vai pro vídeo pelo mesmo caminho do "+": o servidor lê da pasta (cabeçalho X-Meu-Arquivo)
  function enviar(u, it, cab) {
    return fetch(u, {method: 'POST', headers: Object.assign({'X-Nome': encodeURIComponent(it.arquivo), 'X-Meu-Arquivo': encodeURIComponent(it.arquivo)}, cab || {})})
      .then(x => x.json()).catch(() => ({error: 'sem conexão'}));
  }

  window.MeusArquivos = {abrir, enviar};
})();
