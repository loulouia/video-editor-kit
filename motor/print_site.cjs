// Print de notícia/site para inserção: um RECORTE REAL da página na versão de CELULAR, do topo (logo do site)
// até o fim do bloco do título — manchete, subtítulo, autor e data —, antes da foto/texto da matéria.
// Nada é montado: só tira o que flutua por cima (aviso de cookie, anúncio, barra de app).
// Chamado pelo motor/print_site.py (que acha o Chrome e o puppeteer do HyperFrames).
// Uso: node print_site.cjs <url> <saida.png> <chrome>
const puppeteer = require("puppeteer-core");
const [url, saida, chrome] = process.argv.slice(2);

(async () => {
  const browser = await puppeteer.launch({executablePath: chrome, headless: true,
    args: ["--no-sandbox", "--disable-blink-features=AutomationControlled", "--lang=pt-BR"]});
  const page = await browser.newPage();
  await page.setUserAgent("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1");
  await page.setViewport({width: 390, height: 844, deviceScaleFactor: 3, isMobile: true, hasTouch: true});
  try { await page.goto(url, {waitUntil: "networkidle2", timeout: 40000}); } catch (e) { /* segue com o que carregou */ }
  await new Promise(r => setTimeout(r, 2500));
  // matéria que não está em português: o texto da página (do topo até ~4000 px) é traduzido pro português ANTES do
  // print, no próprio lugar (mesma fonte e diagramação, como a tradução do navegador) — Amanda, 2026-11-11.
  // "sem-traduzir" (print_site.py --sem-traduzir) pula este passo.
  let traduzida = false;
  const lang = await page.evaluate(() => (document.documentElement.lang || "").toLowerCase()).catch(() => "");
  if (process.argv[5] !== "sem-traduzir" && !lang.startsWith("pt")) {
    const textos = await page.evaluate(() => {
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); const out = []; let n; window.__tn = [];
      while ((n = w.nextNode())) {
        const t = n.nodeValue.replace(/\s+/g, " ").trim(), el = n.parentElement;
        if (t.length < 2 || !/[A-Za-zÀ-ÿ]/.test(t) || !el || /^(SCRIPT|STYLE|NOSCRIPT|CODE)$/.test(el.tagName)) continue;
        if (el.getBoundingClientRect().top + scrollY > 4000) continue;
        window.__tn.push(n); out.push(t);
      }
      return out;
    }).catch(() => []);
    const trad = [];
    for (let k = 0; k < textos.length; k += 40) {   // em lotes, uma linha por texto
      const lote = textos.slice(k, k + 40);
      try {
        const r = await fetch("https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=pt&dt=t",
          {method: "POST", headers: {"Content-Type": "application/x-www-form-urlencoded"}, body: "q=" + encodeURIComponent(lote.join("\n"))});
        const d = await r.json();
        const linhas = d[0].map(x => x[0]).join("").split("\n");
        if (linhas.length === lote.length) { trad.push(...linhas); continue; }
        throw new Error("linhas não batem");
      } catch (e) {   // lote não bateu: traduz um texto por vez (em paralelo)
        trad.push(...await Promise.all(lote.map(async t => {
          try {
            const r = await fetch("https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=pt&dt=t&q=" + encodeURIComponent(t));
            return (await r.json())[0].map(x => x[0]).join("");
          } catch (e2) { return t; }
        })));
      }
    }
    if (trad.length) {
      await page.evaluate(tr => { window.__tn.forEach((n, i) => { if (tr[i]) n.nodeValue = " " + tr[i].trim() + " "; }); }, trad);
      traduzida = true;
      await new Promise(r => setTimeout(r, 500));
    }
  }

  const caixa = await page.evaluate(async () => {
    const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
      return r.width > 20 && r.height > 8 && s.visibility !== "hidden" && s.display !== "none" && +s.opacity > 0.1; };
    // 1) aceitar/fechar avisos de cookie e pop-ups
    const palavras = /^(aceitar|aceito|accept|accept all|agree|i agree|concordo|ok|got it|entendi|fechar|close|×|✕)$/i;
    for (const b of document.querySelectorAll("button, a[role=button], [role=button]")) {
      if (palavras.test((b.innerText || b.getAttribute("aria-label") || "").trim())) { try { b.click(); } catch (e) {} }
    }
    await new Promise(r => setTimeout(r, 800));
    // 2) tirar o que flutua por cima (banners fixos, barras de app, anúncios)
    for (const el of document.querySelectorAll("body *")) {
      const s = getComputedStyle(el);
      if (s.position !== "fixed" && s.position !== "sticky") continue;
      const r = el.getBoundingClientRect();
      // cabeçalho do site (no topo, baixinho): volta pro lugar dele na página; o resto que flutua (cookie, app, anúncio) sai
      if (r.top < 120 && r.height < 170 && r.height > 20 && !/cookie|consent|gdpr|banner|modal|popup|newsletter/i.test(el.className + " " + el.id))
        el.style.setProperty("position", "relative", "important");
      else if (!el.querySelector("h1")) el.style.setProperty("display", "none", "important");
    }
    for (const el of document.querySelectorAll("iframe, ins, [id^=google_ads], [class*=advert], [class*=-ad-], [class^=ad-], [id^=ad-], " +
        "[aria-label*=dvert], [class*=publicidade], [id*=publicidade], [class*=dfp], [id*=dfp], [id^=div-gpt], [class*=ad-slot], [class*=adslot], [class*=ads-]"))
      el.style.setProperty("display", "none", "important");
    // caixas que só dizem "publicidade"/"advertisement" (o espaço vazio do anúncio)
    for (const el of document.querySelectorAll("div, section, aside")) {
      if (/^\s*(publicidade|advertisement|anúncio|ad)\s*$/i.test(el.innerText || "") && el.getBoundingClientRect().height > 30)
        el.style.setProperty("display", "none", "important");
    }
    window.scrollTo(0, 0);
    // 3) a manchete: o título que mais bate com o título da página (og:title), entre h1/h2 visíveis
    const meta = n => document.querySelector(`meta[property="${n}"], meta[name="${n}"]`)?.content || "";
    const alvo = (meta("og:title") || document.title).toLowerCase();
    const pal = t => new Set(t.toLowerCase().match(/[\p{L}\d%]+/gu) || []);
    const pa = pal(alvo);
    const nota = el => { const p = [...pal(el.innerText)]; return p.length ? p.filter(w => pa.has(w)).length / Math.max(p.length, 3) : 0; };
    let cands = [...document.querySelectorAll("h1, h2, [class*=title], [class*=headline]")].filter(vis).filter(el => el.innerText.trim().length > 8);
    cands.sort((a, b) => nota(b) - nota(a) || (b.tagName === "H1") - (a.tagName === "H1"));
    let h1 = cands[0] && nota(cands[0]) > 0.3 ? cands[0] : [...document.querySelectorAll("h1")].find(vis) || cands[0];
    if (!h1) return null;
    window.scrollTo(0, 0);
    const Y = el => el.getBoundingClientRect().top + scrollY, B = el => el.getBoundingClientRect().bottom + scrollY;
    const topoTit = Y(h1), fimTit = B(h1);
    // 4) onde o bloco do título acaba: subtítulo, autor, data logo abaixo da manchete; para antes da 1ª foto/vídeo grande
    let parada = Infinity;
    for (const m of document.querySelectorAll("img, picture, video, figure, iframe")) {
      if (vis(m) && m.getBoundingClientRect().width > 200 && Y(m) > fimTit - 2) parada = Math.min(parada, Y(m));
    }
    const extras = [...document.querySelectorAll(
      "[class*=subtitle], [class*=sub-title], [class*=dek], [class*=standfirst], [class*=excerpt], [class*=summary], [class*=lead], " +
      "[class*=description], [class*=author], [class*=byline], [rel=author], [itemprop=author], [class*=date], time, [class*=meta], address, h2")]
      .filter(el => vis(el) && Y(el) >= fimTit - 4 && B(el) <= Math.min(parada, fimTit + 520) && (el.innerText || "").trim().length > 1
                    && (el.innerText || "").length < 400);
    let fim = fimTit;
    for (const el of extras.sort((a, b) => Y(a) - Y(b))) { if (Y(el) - fim > 140) break; fim = Math.max(fim, B(el)); }
    // 5) onde começa: no topo do cabeçalho com o logo (se ele está perto), senão logo acima da manchete
    const home = [...document.querySelectorAll("header, [class*=header], [class*=masthead], nav")].filter(vis)
      .filter(el => !el.contains(h1) && B(el) <= topoTit + 2 && topoTit - Y(el) < 700);
    let ini = home.length ? Math.min(...home.map(Y)) : topoTit - 28;
    ini = Math.max(0, ini);
    return {y: ini, h: Math.min(fim + 28, parada) - ini, texto: h1.innerText.trim().slice(0, 120), cabecalho: home.length > 0};
  });

  if (!caixa) { console.log(JSON.stringify({ok: false, erro: "não achei a manchete"})); await browser.close(); return; }
  const largura = await page.evaluate(() => document.documentElement.clientWidth);
  await page.screenshot({path: saida, clip: {x: 0, y: caixa.y, width: largura, height: Math.max(80, caixa.h)}, captureBeyondViewport: true});
  console.log(JSON.stringify({ok: true, cabecalho: caixa.cabecalho, titulo: caixa.texto, traduzida}));
  await browser.close();
})().catch(e => { console.log(JSON.stringify({ok: false, erro: String(e).slice(0, 200)})); process.exit(0); });
