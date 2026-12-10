/* Antes e depois (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Logo
   depois do corte uma linha inclinada entra da direita e para no meio do rosto dela, com um passinho além: à direita da
   linha o vídeo dela já está no visual novo (puxado pra cor que ela escolhe), à esquerda continua como está. Em cima, as
   duas etiquetas ("Antes" e "Depois"), cada uma cortada pela linha quando ela passa, e o botão de arrastar na linha,
   acima da cabeça dela. A linha segura no rosto dela andando com a cabeça quadro a quadro (metade do rosto antes, metade
   depois) e passa ATRÁS dela: risca a sala, nunca o rosto. Perto do corte a linha varre pra esquerda, o visual novo cobre
   a tela inteira um quadro antes do corte, e o botão e a etiqueta saem.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original", embaixo de tudo), ela
   recortada ("voce": só numa faixa em volta da linha, pra linha passar atrás dela) e os dados do quadro: p._rosto (o
   centro do rosto, quadro a quadro), p._cabeca (o topo da cabeça, medido no recorte) e p._legenda (a fonte do vídeo). O
   visual novo é um filtro sobre o que está atrás (saturação, contraste, luz) com um véu da cor escolhida por cima, os
   dois cortados pela linha. Sons: a linha entrando e travando, e a varrida (nesta pasta; o motor põe no vídeo pelo
   EFEITOS_SONS, só pela duração do quadro, então a prévia e o vídeo batem).
   params: antes, depois (as etiquetas), fonte (o motor manda _familia e _peso), visual (a cor do visual novo), cor (a
   linha, o botão e as letras das etiquetas), sons. Só tl.set (um por quadro e por elemento, só quando muda) e tweens na `tl`.
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var INCLINA = 8;              // graus: a linha inclinada (o alto pende pra direita)
  var LINHA = 6;                // px: a grossura da linha
  var FAIXA = 70;               // px de cada lado da linha: onde ela recortada fica por cima (a linha passa atrás dela)
  var BOTAO = 68;               // px: o botão na linha, acima da cabeça dela (com menos espaço, diminui; abaixo de 40, sem botão)
  var FOLGA_BOTAO = 14;         // px: o vão do botão até as etiquetas e até o topo da cabeça
  var ETIQ = {letra: 28, alt: 54, pad: 20, folga: 26, vao: 22, min: 18};
                                // px: as etiquetas (a letra, a altura, o recheio dos lados, a distância da área segura de
                                // cima, o vão até a linha parada, a menor letra quando o texto é comprido)
  var VISUAL = {veu: 0.55, satura: 1.18, contraste: 1.06, luz: 1.03};
                                // o visual novo: a força do véu da cor (mistura suave), a saturação, o contraste e a luz
  var NEUTRA = 0.12;            // cor do visual com menos cor que isso (branco, cinza, preto) = um visual limpo, sem véu que lava
  var LIMPO = {claro: {veu: 0.16, satura: 1.12, contraste: 1.1, luz: 1.07},     // branco/cinza claro: mais claro e nítido, sem estourar
               escuro: {veu: 0.22, satura: 0.92, contraste: 1.12, luz: 0.95}};  // preto/cinza escuro: mais sóbrio, sem afundar
  var DERIVA = 14;              // px: enquanto segura no rosto, a linha anda devagar isso pra esquerda (fica viva)
  var SUAVIZA = 3;              // medidas do rosto de cada lado na média (a linha anda com a cabeça sem tremer)
  // os tempos (s), num quadro de REF segundos; num quadro mais curto tudo encolhe junto
  var ENTRA = 0.24;             // a linha entra da direita e para no rosto, com um passinho além
  var ETIQ_T = [0.12, 0.16];    // as etiquetas entram: quando e quanto levam
  var VARRE = 0.62;             // a linha varre pra esquerda; o visual novo cobre tudo um quadro antes do corte
  var SAI = 0.14;               // o botão e a etiqueta "Depois" saem no fim da varrida
  var REF = 2.4;
  var TOPO = 0.12, ESQ = 0.084, DIR = 0.837;   // a área segura do Instagram (fração da tela): em cima, esquerda, direita
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  var TAN = Math.tan(INCLINA * Math.PI / 180), D = (H / 2) * TAN;    // D: quanto a linha anda de lado do meio até a borda
  var INICIO = W + D + 30, FIM = -D - 30;                            // a linha fora da tela, à direita e à esquerda

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.max(0.2, Math.min(1, duracao / REF)), nq = Math.max(3, Math.round(duracao * 30));
    var nIn = Math.max(2, Math.round(ENTRA * k * 30)), nVar = Math.max(2, Math.round(VARRE * k * 30));
    var fim = nq - 1;                                                // o quadro em que o visual novo já cobre tudo
    var fUp = Math.max(nIn + 1, fim - nVar);
    return {k: k, nq: nq, nIn: nIn, fUp: fUp, fim: fim};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["antes-depois"] = function (p, inicio, duracao) {
    var T = tempos(duracao);
    return [[inicio + 0.02, "entra.wav"], [inicio + Math.max(0.1, T.fUp / 30 - 0.08), "varre.wav"]];
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function rgb(c) { return [1, 3, 5].map(function (i) { return parseInt(c.substr(i, 2), 16) / 255; }); }
  function luz(c) { var v = rgb(c); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; }
  function croma(c) { var v = rgb(c); return Math.max.apply(null, v) - Math.min.apply(null, v); }
  function mix(a, pct, b) { return "color-mix(in srgb, " + a + " " + pct + "%, " + (b || "transparent") + ")"; }
  function voltaAlem(u) { var c = 1.5; return 1 + (c + 1) * Math.pow(u - 1, 3) + c * Math.pow(u - 1, 2); }   // passa um pouco e volta
  function suave(u) { return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; }
  // as regiões cortadas pela linha (cx = onde ela cruza o meio da altura da tela)
  function direita(cx) { return "polygon(" + (cx + D).toFixed(1) + "px 0px, " + (W + 240) + "px 0px, " + (W + 240) + "px " + H + "px, " + (cx - D).toFixed(1) + "px " + H + "px)"; }
  function esquerda(cx) { return "polygon(-240px 0px, " + (cx + D).toFixed(1) + "px 0px, " + (cx - D).toFixed(1) + "px " + H + "px, -240px " + H + "px)"; }
  function faixa(cx) {
    var a = cx + D, b = cx - D;
    return "polygon(" + (a - FAIXA).toFixed(1) + "px 0px, " + (a + FAIXA).toFixed(1) + "px 0px, " + (b + FAIXA).toFixed(1) + "px " + H + "px, " + (b - FAIXA).toFixed(1) + "px " + H + "px)";
  }
  function naAltura(cx, y) { return cx + (H / 2 - y) * TAN; }       // onde a linha passa na altura y

window.EFEITOS["antes-depois"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (sala) sala.style.opacity = 0;
  if (!orig) return;
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  var L = p._legenda || {};
  var cor = hex(p.cor, "#FFFFFF"), vis = hex(p.visual, "#FFFFFF");
  // o visual novo: com cor, o véu dela; sem cor (o destaque branco ou preto), um visual limpo, mais claro ou mais sóbrio
  var V = croma(vis) >= NEUTRA ? VISUAL : luz(vis) >= 0.5 ? LIMPO.claro : LIMPO.escuro;
  // as setas do botão na cor do visual; quando ela some no botão (os dois brancos), preto ou branco pela luz do botão
  var seta = Math.abs(luz(vis) - luz(cor)) >= 0.4 ? vis : luz(cor) > 0.5 ? "#141414" : "#FFFFFF";
  var fam = '"' + (p._familia || L.familia || "sans-serif") + '", sans-serif', peso = Math.max(600, p._peso || L.peso || 700);
  var txA = String(p.antes || "").trim() || "Antes", txD = String(p.depois || "").trim() || "Depois";
  var T = tempos(duracao);
  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }

  // o rosto ao longo do quadro (suavizado), em px; sem rosto, o meio da tela um pouco acima
  var R = (p._rosto || []).filter(function (x) { return x && x.length >= 5 && x[3] > 0 && x[4] > 0; });
  var RS = R.map(function (x, i) {
    var a = Math.max(0, i - SUAVIZA), b = Math.min(R.length - 1, i + SUAVIZA), sx = 0, sy = 0;
    for (var j = a; j <= b; j++) { sx += R[j][1]; sy += R[j][2]; }
    return [x[0] - inicio, sx / (b - a + 1) * W, sy / (b - a + 1) * H];
  });
  function rosto(t) {
    if (!RS.length) return [W / 2, 0.4 * H];
    var k = 0; while (k + 1 < RS.length && RS[k + 1][0] <= t) k++;
    var a = RS[k], b = RS[Math.min(k + 1, RS.length - 1)], u = b[0] > a[0] ? Math.max(0, Math.min(1, (t - a[0]) / (b[0] - a[0]))) : 0;
    return [a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
  }
  function noRosto(t) { var r = rosto(t); return r[0] - (H / 2 - r[1]) * TAN; }   // a linha parada passa pelo meio do rosto

  // onde a linha está em cada quadro (cx no meio da altura da tela)
  var fimSegura = noRosto(T.fUp / 30) - DERIVA;
  function linhaEm(q) {
    var t = q / 30;
    if (q < T.nIn) return INICIO + (noRosto(t) - INICIO) * voltaAlem(q / T.nIn);
    if (q < T.fUp) return noRosto(t) - DERIVA * (q - T.nIn) / Math.max(1, T.fUp - T.nIn);
    return fimSegura + (FIM - fimSegura) * suave(Math.min(1, (q - T.fUp) / Math.max(1, T.fim - T.fUp)));
  }
  var CX = [];
  for (var q = 0; q <= T.nq; q++) CX.push(linhaEm(q));

  // a pilha: o vídeo dela > a linha > ela recortada (só em volta da linha) > o visual novo (filtro + véu) > etiquetas > botão
  orig.style.cssText = CHEIA + "object-fit:cover;";
  el.insertBefore(orig, el.firstChild);
  var linha = div(el, "position:absolute;left:0;top:-90px;width:" + LINHA + "px;height:" + (H + 180) + "px;background:" + cor +
                      ";box-shadow:0 0 14px " + mix("#000", 30) + ";transform-origin:" + (LINHA / 2) + "px " + (H / 2 + 90) + "px;opacity:0");
  if (voce) { voce.style.cssText = CHEIA + "object-fit:cover;"; el.appendChild(voce); }
  var filtro = div(el, CHEIA + "backdrop-filter:saturate(" + V.satura + ") contrast(" + V.contraste + ") brightness(" + V.luz + ");" +
                       "-webkit-backdrop-filter:saturate(" + V.satura + ") contrast(" + V.contraste + ") brightness(" + V.luz + ");");
  var veu = div(el, CHEIA + "background:" + vis + ";mix-blend-mode:soft-light;opacity:" + V.veu);

  // as etiquetas: uma de cada lado, dentro da área segura; a letra diminui se o texto chegar perto da linha parada
  var yE = TOPO * H + ETIQ.folga, xs = [];
  for (var q2 = T.nIn; q2 < T.fUp; q2++) xs.push(naAltura(CX[q2], yE + ETIQ.alt / 2));
  if (!xs.length) xs.push(naAltura(CX[T.nIn] || W / 2, yE + ETIQ.alt / 2));
  var xmin = Math.min.apply(null, xs), xmax = Math.max.apply(null, xs);
  function letraQueCabe(tx, livre) {        // a largura de uma letra maiúscula com o espaçamento: ~0,8 da letra
    var larg = Array.from(tx).length * 0.8 * ETIQ.letra + 2 * ETIQ.pad + (tx === txD ? 22 : 0);
    return Math.max(ETIQ.min, Math.min(ETIQ.letra, Math.floor(ETIQ.letra * livre / larg)));
  }
  function etiqueta(tx, ladoEsq, livre) {   // a etiqueta escura com letra clara, ou clara com letra escura (a letra nunca some)
    var caixa = div(el, CHEIA);                // a caixa da tela inteira: a linha corta por ela
    var f = letraQueCabe(tx, livre), alt = Math.round(ETIQ.alt * Math.max(0.75, f / ETIQ.letra));
    var pill = div(caixa, "position:absolute;top:" + yE + "px;" + (ladoEsq ? "left:" + Math.round(ESQ * W + 8) : "right:" + Math.round(W - DIR * W + 8)) +
                          "px;height:" + alt + "px;box-sizing:border-box;padding:0 " + ETIQ.pad + "px;border-radius:" + Math.round(alt / 2) + "px;" +
                          "background:" + (luz(cor) > 0.5 ? mix("#000", 46) : mix("#FFF", 70)) + ";color:" + cor + ";font-family:" + fam + ";font-weight:" + peso + ";font-size:" + f +
                          "px;line-height:" + alt + "px;letter-spacing:.14em;text-transform:uppercase;white-space:nowrap;display:flex;align-items:center;" +
                          "box-shadow:0 6px 18px " + mix("#000", 22) + ";opacity:0");
    if (!ladoEsq) div(pill, "width:12px;height:12px;border-radius:6px;margin-right:10px;flex:none;background:" + vis + ";box-shadow:0 0 0 2px " + mix(cor, 70));
    pill.appendChild(doc.createTextNode(tx));
    return caixa;
  }
  var eA = etiqueta(txA, true, xmin - ETIQ.vao - (ESQ * W + 8));
  var eD = etiqueta(txD, false, (DIR * W - 8) - (xmax + ETIQ.vao));

  // o botão: na linha, entre as etiquetas e o topo da cabeça (o mais alto do quadro); sem espaço, sem botão
  var topos = R.map(function (x) { return (x[2] - x[4]) * H; });
  if (p._cabeca > 0) topos.push(p._cabeca * H);
  var cabeca = topos.length ? Math.min.apply(null, topos) : 0.3 * H;
  var y0 = yE + ETIQ.alt + FOLGA_BOTAO, y1 = cabeca - FOLGA_BOTAO, tam = Math.min(BOTAO, y1 - y0), botao = null, yB = 0;
  if (tam >= 40) {
    yB = (y0 + y1) / 2;
    botao = div(el, "position:absolute;left:0;top:0;width:" + tam + "px;height:" + tam + "px;border-radius:50%;background:" + cor +
                    ";box-shadow:0 6px 18px " + mix("#000", 32) + ";transform-origin:50% 50%");
    var svg = doc.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 100 100"); svg.setAttribute("width", tam); svg.setAttribute("height", tam);
    svg.style.cssText = "display:block";
    ["M40 34 L22 50 L40 66 Z", "M60 34 L78 50 L60 66 Z"].forEach(function (d) {
      var pth = doc.createElementNS(NS, "path");
      pth.setAttribute("d", d); pth.setAttribute("fill", seta); pth.setAttribute("stroke", seta);
      pth.setAttribute("stroke-width", "6"); pth.setAttribute("stroke-linejoin", "round");
      svg.appendChild(pth);
    });
    botao.appendChild(svg);
  }

  // quadro a quadro: a linha, a faixa dela por cima, o visual novo, as etiquetas cortadas e o botão (só o que muda)
  var antes = {};
  function poe(chave, alvo, v, q) {
    var js = JSON.stringify(v);
    if (antes[chave] === js) return;
    if (antes[chave] === undefined) tl.fromTo(alvo, v, Object.assign({duration: QD, ease: "none", immediateRender: true}, v), inicio + q / 30);
    else tl.set(alvo, v, inicio + q / 30);
    antes[chave] = js;
  }
  for (var q3 = 0; q3 <= T.nq; q3++) {
    var cx = CX[q3], dir = direita(cx);
    poe("linha", linha, {x: +(cx - LINHA).toFixed(1), rotation: INCLINA}, q3);
    if (voce) poe("voce", voce, {clipPath: faixa(cx - LINHA / 2)}, q3);
    poe("filtro", filtro, {clipPath: dir}, q3);
    poe("veu", veu, {clipPath: dir}, q3);
    poe("eD", eD, {clipPath: dir}, q3);
    poe("eA", eA, {clipPath: esquerda(cx - LINHA)}, q3);
    if (botao) poe("botao", botao, {x: +(naAltura(cx, yB) - LINHA / 2 - tam / 2).toFixed(1), y: +(yB - tam / 2).toFixed(1)}, q3);
  }

  // a linha aparece no 1º quadro (ainda fora da tela); as etiquetas entram; no fim o botão e o "Depois" saem
  var k = T.k, fimT = T.fim / 30;
  tl.fromTo(linha, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: true}, inicio);
  tl.fromTo([eA.firstChild, eD.firstChild], {opacity: 0, y: 10}, {opacity: 1, y: 0, duration: ETIQ_T[1] * k, ease: "power3.out", stagger: 0.04 * k,
            immediateRender: true}, inicio + ETIQ_T[0] * k);
  if (botao) tl.to(botao, {scale: 0.4, opacity: 0, duration: SAI * k, ease: "power2.in"}, inicio + fimT - SAI * k);
  tl.to(eD.firstChild, {opacity: 0, duration: (SAI - 0.02) * k, ease: "power1.in"}, inicio + fimT - (SAI - 0.02) * k);
};
})();
