/* Ditado por voz nos comentários das páginas do editor (video.html, midias.html).
   Põe um botão 🎤 em cada caixa de comentário (<textarea>). Clicou: fala; o texto entra na caixa enquanto ela fala.
   Clicou de novo (ou parou de falar): o comentário é salvo como se tivesse sido digitado (dispara "input" e "change").
   Usa o reconhecimento de voz do próprio navegador (Chrome, Edge, Safari), em português. Firefox não tem: o botão
   aparece apagado com a explicação. Enquanto dita, window.__ditando = true (as páginas não se redesenham). */
(function () {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const css = document.createElement('style');
  css.textContent = `
  .ditado-box{position:relative;display:block}
  .ditado-box>textarea{padding-right:38px!important}
  .ditado-btn{position:absolute;right:6px;top:6px;width:28px;height:28px;border:0;border-radius:50%;cursor:pointer;
    background:var(--bg3,#eee);color:var(--txt,#222);font-size:15px;line-height:28px;padding:0;display:flex;align-items:center;justify-content:center}
  .ditado-btn:hover{filter:brightness(.92)}
  .ditado-btn.on{background:#e5484d;color:#fff;animation:ditado-pulso 1.2s infinite}
  .ditado-btn[disabled]{opacity:.35;cursor:default}
  @keyframes ditado-pulso{0%{box-shadow:0 0 0 0 rgba(229,72,77,.55)}70%{box-shadow:0 0 0 8px rgba(229,72,77,0)}100%{box-shadow:0 0 0 0 rgba(229,72,77,0)}}`;
  document.head.appendChild(css);

  let atual = null;   // {rec, ta, btn}

  function parar() {
    if (!atual) return;
    const {rec, ta, btn} = atual;
    atual = null;
    window.__ditando = false;
    btn.classList.remove('on'); btn.title = 'Ditar por voz';
    try { rec.stop(); } catch (e) {}
    ta.dispatchEvent(new Event('input', {bubbles: true}));
    ta.dispatchEvent(new Event('change', {bubbles: true}));   // salva como se tivesse digitado
  }

  function comecar(ta, btn) {
    if (atual) { const era = atual.ta; parar(); if (era === ta) return; }
    const rec = new SR();
    rec.lang = 'pt-BR'; rec.continuous = true; rec.interimResults = true;
    const base = ta.value.replace(/\s+$/, '');
    let final = '';
    rec.onresult = ev => {
      let prov = '';
      for (let i = ev.resultIndex; i < ev.results.length; i++) {
        const t = ev.results[i][0].transcript;
        if (ev.results[i].isFinal) final += t; else prov += t;
      }
      const falado = (final + prov).trim();
      ta.value = base + (base && falado ? ' ' : '') + falado;
      ta.scrollTop = ta.scrollHeight;
    };
    rec.onerror = ev => {
      if (ev.error === 'not-allowed' || ev.error === 'service-not-allowed')
        (window.avisar || alert)('O navegador não deixou usar o microfone', {texto: 'Clique no cadeado ao lado do endereço da página e permita o microfone.'});
      else if (ev.error === 'network')
        (window.avisar || alert)('O ditado precisa de internet pra funcionar', {texto: 'Confira a conexão e tente de novo.'});
    };
    rec.onend = () => { if (atual && atual.rec === rec) parar(); };
    atual = {rec, ta, btn};
    window.__ditando = true;
    btn.classList.add('on'); btn.title = 'Parar o ditado';
    ta.focus();
    try { rec.start(); } catch (e) { parar(); }
  }

  function enfeitar(ta) {
    if (ta.dataset.ditado) return;
    ta.dataset.ditado = '1';
    const box = document.createElement('span');
    box.className = 'ditado-box';
    ta.parentNode.insertBefore(box, ta);
    box.appendChild(ta);
    const btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'ditado-btn'; btn.textContent = '🎤';
    if (!SR) { btn.disabled = true; btn.title = 'Este navegador não tem ditado por voz — use o Chrome ou o Safari'; }
    else btn.title = 'Ditar por voz';
    btn.addEventListener('mousedown', e => e.preventDefault());   // a caixa continua com o foco (a página não se redesenha)
    btn.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); if (SR) comecar(ta, btn); });
    box.appendChild(btn);
  }

  function varrer() { document.querySelectorAll('textarea:not([data-ditado])').forEach(enfeitar); }
  new MutationObserver(varrer).observe(document.documentElement, {childList: true, subtree: true});
  document.addEventListener('DOMContentLoaded', varrer);
  varrer();
})();
