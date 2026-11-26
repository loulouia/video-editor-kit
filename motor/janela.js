// Janelas de aviso e confirmação no visual do LOULOU Studios (Amanda, 2026-11-12: "tem que ficar como se fosse built in
// com o design do sistema, não vinda do navegador"). Nunca usar confirm()/alert()/prompt() do navegador nas páginas:
//   const ok = await confirmar('Descartar as mudanças do rascunho?', {texto: 'O vídeo continua como está.', ok: 'Descartar', perigo: true});
//   const ok = await confirmar('…', {cancelar: 'Deixar como está', ok: 'Quero mexer', destaque: 'cancelar'});  // o seguro em destaque
//   await avisar('O ditado precisa de internet', {texto: 'Confira a conexão e tente de novo.'});
//   await avisar('…', {texto: '…', copiar: 'texto pronto pra copiar', ok: 'Fechar'});   // caixa com o botão Copiar
//   const nome = await pedirTexto('Nome do estilo', {texto: '…', valor: '', ok: 'Salvar'});   // null = cancelou
// Carregado por /janela.js (servidor.py) no video.html e no midias.html. Centro da tela, fundo desfocado, entra subindo
// e saindo do desfoque (o mesmo movimento do dashboard); Esc ou clique fora = cancelar; Enter = confirmar.
(function () {
  const css = `
  .jn-fundo{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;padding:20px;
    background:rgba(241,240,237,.55);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);animation:jnFundo .25s ease both}
  .jn-card{width:min(440px,100%);background:#fff;border-radius:26px;padding:30px 30px 24px;text-align:center;
    box-shadow:0 40px 100px -30px rgba(0,0,0,.45),0 0 0 1px rgba(20,18,15,.06);animation:jnIn .55s cubic-bezier(.2,.8,.2,1) both;
    font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Inter','Helvetica Neue',Arial,sans-serif;color:#141414}
  .jn-t{font-family:'Playfair Display',Georgia,'Times New Roman',serif;font-size:24px;line-height:1.2;margin:0 0 10px}
  .jn-p{font-size:14px;line-height:1.5;color:#6c6964;margin:0 0 22px}
  .jn-bt{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
  .jn-bt button{border-radius:999px;padding:12px 24px;font:600 14px inherit;font-family:inherit;cursor:pointer;transition:transform .15s}
  .jn-bt button:hover{transform:translateY(-1px)}
  .jn-bt button:focus{outline:none}.jn-bt button:focus-visible{outline:2px solid rgba(20,18,15,.25);outline-offset:3px}
  .jn-nao{border:1px solid rgba(20,18,15,.12);background:#fff;color:#141414}
  .jn-sim{border:0;background:#141414;color:#fff;box-shadow:0 10px 24px -10px rgba(0,0,0,.5)}
  .jn-sim.perigo{background:#c9303e}
  .jn-in{width:100%;box-sizing:border-box;margin:-8px 0 20px;padding:12px 16px;border-radius:14px;border:1px solid rgba(20,18,15,.16);
    font:500 15px inherit;font-family:inherit;color:#141414;background:#faf9f7;outline:none}
  .jn-in:focus{border-color:#141414;background:#fff}
  .jn-card:has(.jn-cp){width:min(520px,100%)}
  .jn-cp{position:relative;text-align:left;margin:-8px 0 20px;background:#f6f4ef;border:1px solid rgba(20,18,15,.1);border-radius:16px;padding:14px 16px 52px}
  .jn-cp pre{margin:0;white-space:pre-wrap;word-break:break-word;font:500 13px/1.5 ui-monospace,'SF Mono',Menlo,monospace;color:#141414;max-height:220px;overflow:auto}
  .jn-cpb{position:absolute;right:10px;bottom:10px;border:0;border-radius:999px;padding:9px 18px;background:#141414;color:#fff;font:600 13px inherit;font-family:inherit;cursor:pointer}
  .jn-cpb.ok{background:#2f7d4f}
  .jn-sai{animation:jnSai .22s ease both}
  .jn-pulsa{animation:jnPulsa 1.6s ease-in-out infinite}
  @keyframes jnPulsa{0%,100%{transform:scale(1);box-shadow:0 10px 24px -10px rgba(0,0,0,.5),0 0 0 0 rgba(20,18,15,.35)}
    50%{transform:scale(1.04);box-shadow:0 10px 24px -10px rgba(0,0,0,.5),0 0 0 9px rgba(20,18,15,0)}}
  @keyframes jnFundo{from{opacity:0}to{opacity:1}}
  @keyframes jnIn{0%{opacity:0;filter:blur(10px);transform:translateY(16px) scale(.96)}100%{opacity:1;filter:none;transform:none}}
  @keyframes jnSai{to{opacity:0;filter:blur(6px)}}`;
  function estilo() {
    if (document.getElementById('jn-css')) return;
    const s = document.createElement('style'); s.id = 'jn-css'; s.textContent = css; document.head.appendChild(s);
  }
  const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  function abrir(titulo, o, comCancelar) {
    estilo();
    // destaque: 'cancelar' = o caminho seguro é o principal (preto, pulsando, com o foco e o Enter); o outro fica branco
    const seguro = comCancelar && o.destaque === 'cancelar';
    return new Promise(res => {
      const f = document.createElement('div'); f.className = 'jn-fundo'; f.setAttribute('role', 'dialog'); f.setAttribute('aria-modal', 'true');
      f.innerHTML = `<div class="jn-card"><div class="jn-t">${esc(titulo)}</div>${o.texto ? `<p class="jn-p">${esc(o.texto)}</p>` : '<div style="height:12px"></div>'}${o.copiar ? `<div class="jn-cp"><pre>${esc(o.copiar)}</pre><button class="jn-cpb">Copiar</button></div>` : ''}${o.campo ? `<input class="jn-in" maxlength="${o.max || 40}" placeholder="${esc(o.placeholder || '')}" value="${esc(o.valor || '')}">` : ''}
        <div class="jn-bt">${comCancelar ? `<button class="${seguro ? 'jn-sim jn-pulsa' : 'jn-nao'}">${esc(o.cancelar || 'Cancelar')}</button>` : ''}
        <button class="${seguro ? 'jn-nao' : 'jn-sim' + (o.perigo ? ' perigo' : '')}">${esc(o.ok || (comCancelar ? 'Confirmar' : 'Entendi'))}</button></div></div>`;
      const fim = v => { removeEventListener('keydown', tecla, true); f.classList.add('jn-sai'); setTimeout(() => f.remove(), 220); res(v); };
      const tecla = e => {
        if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); fim(false); }
        else if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); if (inp) { if (val()) fim(val()); } else fim(!seguro); }
        else if (e.key === ' ') { e.stopPropagation(); }          // a barra de espaço não toca o vídeo atrás da janela
      };
      f.addEventListener('click', e => { if (e.target === f) fim(false); });
      const bs = f.querySelectorAll('.jn-bt button'), bOk = bs[bs.length - 1], bNao = comCancelar ? bs[0] : null;
      const inp = f.querySelector('.jn-in'), cpb = f.querySelector('.jn-cpb');
      if (cpb) cpb.onclick = async e => {     // copiar o texto pronto (o pedido pro chat do Claude)
        e.stopPropagation();
        let ok = false;
        try { await navigator.clipboard.writeText(o.copiar); ok = true; } catch (err) {
          const t = document.createElement('textarea'); t.value = o.copiar; t.style.position = 'fixed'; t.style.opacity = '0';
          document.body.appendChild(t); t.select(); try { ok = document.execCommand('copy'); } catch (e2) {} t.remove();
        }
        cpb.textContent = ok ? '✓ Copiado · cole no chat do Claude' : 'Selecione o texto e copie'; cpb.classList.toggle('ok', ok);
      };
      const val = () => inp ? inp.value.trim() : true;
      bOk.onclick = () => { if (inp && !val()) { inp.focus(); return; } fim(val()); };
      if (bNao) bNao.onclick = () => fim(false);
      addEventListener('keydown', tecla, true);
      document.body.appendChild(f);
      if (inp) { inp.focus(); inp.select(); } else (seguro ? bNao : bOk).focus();
    });
  }
  window.confirmar = (titulo, o = {}) => abrir(titulo, o, true);
  window.avisar = (titulo, o = {}) => abrir(titulo, o, false);
  // campo de texto no visual do sistema (no lugar do prompt() do navegador): devolve o texto, ou null se cancelou
  window.pedirTexto = (titulo, o = {}) => abrir(titulo, Object.assign({campo: true, ok: 'Salvar'}, o), true).then(v => v || null);
})();

// BALÃO DO SISTEMA (Amanda, 2026-11-18: "demora muito pra aparecer essa mensagem quando passo o cursor, e ainda aparece
// FEIO"): o balão cinza do navegador (atributo title) demora ~1 s e não segue o visual. Aqui, todo elemento com title (ou
// data-dica) das páginas que carregam /janela.js ganha o balão do sistema: aparece em 0,12 s, cartão preto com cantos
// arredondados (o mesmo do "i" das versões), embaixo do elemento (ou em cima, sem espaço), sempre dentro da tela. O title
// vira data-dica na primeira passada do mouse (o do navegador não aparece junto); o botão sem nome ganha aria-label.
(function () {
  const css = `.jn-dica{position:fixed;z-index:10000;max-width:300px;padding:9px 12px;border-radius:12px;background:#111;color:#f3efe6;
    font:500 12.5px/1.45 -apple-system,BlinkMacSystemFont,'Inter','Helvetica Neue',Arial,sans-serif;text-align:left;
    box-shadow:0 14px 32px -14px rgba(0,0,0,.55);pointer-events:none;opacity:0;transform:translateY(-3px);transition:opacity .12s,transform .12s}
  .jn-dica.on{opacity:1;transform:none}`;
  let bal = null, alvo = null, tempo = null;
  function caixa() {
    if (bal) return bal;
    if (!document.getElementById('jn-dica-css')) { const s = document.createElement('style'); s.id = 'jn-dica-css'; s.textContent = css; document.head.appendChild(s); }
    bal = document.createElement('div'); bal.className = 'jn-dica'; bal.setAttribute('role', 'tooltip'); document.body.appendChild(bal);
    return bal;
  }
  function esconder() { clearTimeout(tempo); alvo = null; if (bal) bal.classList.remove('on'); }
  function mostrar(el) {
    const b = caixa(); b.textContent = el.dataset.dica; b.classList.remove('on');
    const r = el.getBoundingClientRect(), w = b.offsetWidth, h = b.offsetHeight, m = 8;
    let x = Math.min(Math.max(m, r.left + r.width / 2 - w / 2), innerWidth - w - m);
    let y = r.bottom + 8; if (y + h > innerHeight - m) y = Math.max(m, r.top - h - 8);
    b.style.left = x + 'px'; b.style.top = y + 'px';
    requestAnimationFrame(() => { if (alvo === el) b.classList.add('on'); });
  }
  document.addEventListener('mouseover', e => {
    const el = e.target.closest && e.target.closest('[title],[data-dica]');
    if (!el || el === alvo) return;
    if (el.hasAttribute('title')) {
      const t = el.getAttribute('title').trim(); el.removeAttribute('title');
      if (t) { el.dataset.dica = t; if (!el.getAttribute('aria-label') && !el.textContent.trim()) el.setAttribute('aria-label', t); }
    }
    if (!el.dataset.dica) return;
    esconder(); alvo = el; tempo = setTimeout(() => { if (alvo === el && el.isConnected) mostrar(el); }, 120);
  }, true);
  document.addEventListener('mouseout', e => { if (alvo && !(e.relatedTarget && alvo.contains(e.relatedTarget))) esconder(); }, true);
  ['mousedown', 'scroll', 'keydown'].forEach(ev => addEventListener(ev, esconder, true));
})();
