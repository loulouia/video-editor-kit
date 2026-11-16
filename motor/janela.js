// Janelas de aviso e confirmação no visual do LOULOU Studios (Amanda, 2026-11-12: "tem que ficar como se fosse built in
// com o design do sistema, não vinda do navegador"). Nunca usar confirm()/alert()/prompt() do navegador nas páginas:
//   const ok = await confirmar('Descartar as mudanças do rascunho?', {texto: 'O vídeo continua como está.', ok: 'Descartar', perigo: true});
//   const ok = await confirmar('…', {cancelar: 'Deixar como está', ok: 'Quero mexer', destaque: 'cancelar'});  // o seguro em destaque
//   await avisar('O ditado precisa de internet', {texto: 'Confira a conexão e tente de novo.'});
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
      f.innerHTML = `<div class="jn-card"><div class="jn-t">${esc(titulo)}</div>${o.texto ? `<p class="jn-p">${esc(o.texto)}</p>` : '<div style="height:12px"></div>'}
        <div class="jn-bt">${comCancelar ? `<button class="${seguro ? 'jn-sim jn-pulsa' : 'jn-nao'}">${esc(o.cancelar || 'Cancelar')}</button>` : ''}
        <button class="${seguro ? 'jn-nao' : 'jn-sim' + (o.perigo ? ' perigo' : '')}">${esc(o.ok || (comCancelar ? 'Confirmar' : 'Entendi'))}</button></div></div>`;
      const fim = v => { removeEventListener('keydown', tecla, true); f.classList.add('jn-sai'); setTimeout(() => f.remove(), 220); res(v); };
      const tecla = e => {
        if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); fim(false); }
        else if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); fim(!seguro); }
        else if (e.key === ' ') { e.stopPropagation(); }          // a barra de espaço não toca o vídeo atrás da janela
      };
      f.addEventListener('click', e => { if (e.target === f) fim(false); });
      const bs = f.querySelectorAll('.jn-bt button'), bOk = bs[bs.length - 1], bNao = comCancelar ? bs[0] : null;
      bOk.onclick = () => fim(true);
      if (bNao) bNao.onclick = () => fim(false);
      addEventListener('keydown', tecla, true);
      document.body.appendChild(f);
      (seguro ? bNao : bOk).focus();
    });
  }
  window.confirmar = (titulo, o = {}) => abrir(titulo, o, true);
  window.avisar = (titulo, o = {}) => abrir(titulo, o, false);
})();
