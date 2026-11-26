// LEGENDA EM BLOCOS (palavra por palavra) — o encaixe das linhas, PORTA ÚNICA do vídeo e do celular (Amanda, 2026-11-19:
// "NÃO PODE TER NENHUMA DIFERENÇA. O que o usuário vê deve ser o que ele recebe!"). O gerar.py embute este arquivo na
// composição do vídeo; a página do vídeo (video.html) carrega /legenda_pp.js. Mudou aqui, muda nos dois.
//  ajustarLinhasPP: a mesma conta do motor/legenda_pp.py (o testar.py confere que as duas dão o mesmo resultado)
//  capLayoutPP(box, cfg): linhas quase encostadas, cada uma desce até a tinta quase tocar a de cima, coluna por coluna;
//    centraliza pela tinta; encolhe a letra se passar da área segura. cfg = {peso, fam, folga_linhas, folga_minima, lim, limTop}
//    (lim e limTop em px da tela de 1920)
function ajustarLinhasPP(linhas, dest, mede, liga, maxw, escPad, emin) {
  const novas = [], escalas = [], pend = linhas.map(l => l.slice()), arr = x => Math.round(x * 100) / 100;
  const tem = ln => ln.some(k => dest.has(k));
  while (pend.length) {
    const ln = pend.shift();
    if (mede(ln, escPad) <= maxw) { novas.push(ln); escalas.push(null); continue; }
    if (tem(ln)) {
      let e = escPad;
      while (e > emin && mede(ln, e) > maxw) e = arr(e - 0.02);
      if (mede(ln, e) <= maxw) { novas.push(ln); escalas.push(e); continue; }
    }
    const lig = ks => ks.every(k => liga(k));
    const cortes = [];
    for (let x = 1; x < ln.length; x++)
      if (!(dest.has(ln[x - 1]) && dest.has(ln[x]) && ln[x] === ln[x - 1] + 1) && !lig(ln.slice(0, x)) && !lig(ln.slice(x))) cortes.push(x);
    if (cortes.length) {
      const total = mede(ln, escPad);
      let corte = cortes[0];
      cortes.forEach(x => { if (Math.abs(total / 2 - mede(ln.slice(0, x), escPad)) < Math.abs(total / 2 - mede(ln.slice(0, corte), escPad))) corte = x; });
      pend.unshift(ln.slice(0, corte), ln.slice(corte)); continue;
    }
    let e = escPad;
    while (e > 1 && mede(ln, e) > maxw) e = arr(e - 0.02);
    novas.push(ln); escalas.push(tem(ln) ? e : null);
  }
  return [novas, escalas];
}
const cvPP = typeof document !== 'undefined' ? document.createElement('canvas') : null;
const cxPP = cvPP ? cvPP.getContext('2d', { willReadFrequently: true }) : null;
function perfilPP(l, cfg) {
  // desenho real da linha: em cada coluna, quanto a tinta sobe acima e desce abaixo da linha de base
  const spans = [...l.querySelectorAll('.cw')];
  const fsMax = Math.max(...spans.map((s) => parseFloat(getComputedStyle(s).fontSize)));
  const w = l.offsetWidth, pad = Math.ceil(fsMax * 0.4), H = Math.ceil(fsMax * 2.2), base = Math.ceil(fsMax * 1.4);
  cvPP.width = w + 2 * pad; cvPP.height = H; cxPP.clearRect(0, 0, cvPP.width, H);
  // a letra como ela está desenhada (itálico inclusive): no vídeo a fonte já é a itálica; no celular é a família com as duas
  spans.forEach((s) => { const cs = getComputedStyle(s); cxPP.font = `${cs.fontStyle} ${cfg.peso} ${cs.fontSize} ${cfg.fam}`;
    cxPP.letterSpacing = cs.letterSpacing; cxPP.fillText(s.textContent, pad + s.offsetLeft, base); });
  const d = cxPP.getImageData(0, 0, cvPP.width, H).data, up = {}, down = {};
  let left = Infinity, right = -Infinity, upMax = 0, downMax = 0;
  for (let x = 0; x < cvPP.width; x++) {
    let t = -1, b = -1;
    for (let y = 0; y < H; y++) if (d[(y * cvPP.width + x) * 4 + 3] > 60) { if (t < 0) t = y; b = y; }
    if (t >= 0) { const c = x - pad; up[c] = base - t; down[c] = b - base; left = Math.min(left, c); right = Math.max(right, c);
      upMax = Math.max(upMax, base - t); downMax = Math.max(downMax, b - base); }
  }
  return { w, up, down, left, right, upMax, downMax };
}
function capLayoutPP(box, cfg) {
  if (!box) return;
  const lines = [...box.querySelectorAll('.cap-l')], boxW = box.clientWidth;
  if (!lines.length) return;
  let P = lines.map((l) => perfilPP(l, cfg));
  lines.forEach((l, i) => { const iw = P[i].right - P[i].left + 1; if (iw > boxW) { l.style.fontSize = (boxW / iw) + 'em'; P[i] = perfilPP(l, cfg); } });
  // centraliza pela tinta (o itálico pende pra direita), nunca passando das margens
  const lx = P.map((p) => { const x0 = (boxW - p.w) / 2, dx = boxW / 2 - (x0 + (p.left + p.right) / 2); return { x0: x0 + dx, dx }; });
  lines.forEach((l, i) => (l.style.transform = `translateX(-50%) translateX(${lx[i].dx}px)`));
  const met = (s) => { const cs = getComputedStyle(s), fs = parseFloat(cs.fontSize); cxPP.font = `${cs.fontStyle} ${cfg.peso} ${fs}px ${cfg.fam}`;
    const m = cxPP.measureText('x'); return { asc: m.fontBoundingBoxAscent, xh: m.actualBoundingBoxAscent }; };
  const folga = cfg.folga_linhas * met(box).xh;
  const minimo = cfg.folga_minima * parseFloat(getComputedStyle(box).fontSize), viz = Math.round(minimo);
  let prev = null;
  lines.forEach((l, i) => {
    let asc = 0, xh = 0;
    l.querySelectorAll('.cw').forEach((s) => { const k = met(s); asc = Math.max(asc, k.asc); xh = Math.max(xh, k.xh); });
    let base;
    if (prev === null) base = P[i].upMax;
    else {
      let precisa = 0;
      for (const c in P[i].up) {
        const X = lx[i].x0 + Number(c);
        for (let d = -viz; d <= viz; d++) { const dn = P[i - 1].down[Math.round(X + d - lx[i - 1].x0)];
          if (dn !== undefined) precisa = Math.max(precisa, dn + minimo + P[i].up[c]); }
      }
      base = prev + Math.max(folga + xh, precisa);
    }
    l.style.top = (base - asc) + 'px';
    prev = base;
  });
  const h = prev + Math.max(0, P[P.length - 1].downMax) + 2;
  box.style.height = h + 'px';
  const lim = cfg.lim, limTop = cfg.limTop, c = box.offsetTop;
  if (c + h / 2 > lim || c - h / 2 < limTop) {
    const k = Math.min(lim - (c - h / 2), (c + h / 2) - limTop) / h;   // área segura do editor
    if (k < 1 && !box.dataset.enc) { box.dataset.enc = 1; box.style.fontSize = (parseFloat(getComputedStyle(box).fontSize) * Math.max(0.7, k)) + 'px'; lines.forEach((l) => (l.style.fontSize = '')); return capLayoutPP(box, cfg); }
  }
}
// palavras de ligação da legenda em blocos (= LIG_PP do motor/legenda_pp.py; o testar.py confere que são iguais)
const LIG_PP = new Set(['pra', 'para', 'de', 'do', 'da', 'dos', 'das', 'que', 'e', 'o', 'a', 'os', 'as', 'um', 'uma', 'no', 'na',
  'nos', 'nas', 'com', 'em', 'por', 'se', 'ao', 'aos', 'à', 'às', 'pelo', 'pela', 'num', 'numa', 'mas', 'ou', 'nem']);
if (typeof module !== 'undefined') module.exports = { ajustarLinhasPP, LIG_PP };
