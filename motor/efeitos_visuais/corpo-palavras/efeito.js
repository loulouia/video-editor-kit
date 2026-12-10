/* Corpo de palavras (Amanda, 2026-12-06; camada "camadas"; base: a lógica de um efeito do Reel kit, reescrita aqui). Ela vira
   as próprias palavras: uma linha fina desce pela tela e, acima dela, o quadro vira uma página de letras, a fala dela do
   quadro escrita de novo e de novo, colada, com um pontinho entre as palavras. Cada letra tem a cor do vídeo dela embaixo
   dela, então ela continua ali, falando, feita de letras; a sala fica em letras apagadas sobre o fundo escuro. O texto
   sobe uma linha a cada poucos quadros e ela fica parada. As letras diminuem em passos (com um tique) até o rosto ficar
   nítido; a palavra que ela está falando acende na cor de destaque em todo lugar em que aparece, como a busca de um
   editor de texto (com a luz de onde ela está: forte nela, apagada na sala). Perto do corte a linha sobe de volta e o vídeo dela volta inteiro, um quadro antes do corte.
   Ela é o próprio quadro: a boca continua na fala. As letras são um molde (brancas no escuro) multiplicado sobre ela
   recortada ("voce", com os meios-tons clareados pra a roupa escura virar letra que se lê) e a sala sem ela ("sala",
   apagada); o vídeo dela ("original") fica por baixo, abaixo da linha.
   O motor entrega pronto, dentro da caixa do efeito (a tela inteira), o vídeo dela ("original"), ela recortada ("voce"),
   a sala sem ela ("sala") e p._palavras (a fala do quadro com os tempos: o texto e a palavra que acende). Sons: a linha
   descendo, um tique a cada passo das letras e a linha subindo (nesta pasta; o motor põe no vídeo pelo EFEITOS_SONS, só
   pela duração do quadro, então a prévia e o vídeo batem).
   params: fonte (o motor manda _familia e _peso), fundo (o chão escuro da página), destaque (a linha e a palavra falada), sons.
   Só tweens na `tl`. Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var TAMANHOS = [40, 29, 21, 15];   // px: a letra em cada passo, da grossa à fina (na última o rosto fica nítido)
  var ENTRELINHA = 1.04;        // a altura de cada linha, em vezes a letra (apertada: mais imagem, menos vão)
  var PESO = 800;               // o peso da letra (grossa = mais imagem dela); a fonte que não tem fica no mais grosso dela
  var SOBE_UMA = [6, 5, 4, 3];  // quadros: o texto sobe uma linha a cada tantos quadros, em cada tamanho
  var ENTRA = 0.08;             // s: quando a linha começa a descer
  var DESCE = 0.34;             // s que a linha leva de cima a baixo
  var PASSOS = [0.39, 0.52, 0.65];  // quando as letras diminuem: fração do caminho entre o fim da descida e a subida
  var SOBE = 0.45;              // s que a linha leva pra subir (chega em cima um quadro antes do corte)
  var REF = 1.8;                // s: quadro mais curto que isso encolhe todos os tempos junto
  var MEIOS_TONS = 0.6;         // abaixo de 1 clareia os meios-tons dela (o cabelo e a roupa escura viram letras que se leem)
  var CONTRASTE = 1.2;          // o contraste dela (os olhos e a boca continuam marcados nas letras)
  var SATURA = 1.15;            // a cor dela nas letras, um pouco mais viva
  var LUZ_SALA = 0.26;          // o brilho da sala nas letras (a sala em letras apagadas, ela em destaque)
  var FANTASMA = 0.4;           // quanto da imagem aparece entre as letras (0 = só as letras)
  var ACESA = 0.2;              // s: o mínimo que a palavra falada fica acesa
  var LINHA = 3;                // px: a espessura da linha
  var BRILHO_LINHA = 18;        // px: o brilho em volta da linha
  var SOBRA = 30;               // px: o texto passa um pouco dos lados (a beirada das linhas fica fora da tela)
  var FUNDO_MAX = 0.2;          // a luz máxima do fundo: cor clara vira a mesma cor escurecida (as letras nunca somem nele)
  var SEM_COR = 0.15;           // destaque branco, cinza ou preto (menos cor que isso): a palavra falada acende clara
  var W = 1080, H = 1920, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  // os tempos: a mesma conta pro desenho e pros sons (só pela duração do quadro)
  function tempos(duracao) {
    var k = Math.max(0.1, Math.min(1, duracao / REF)), fim = Math.max(2 * QD, duracao - QD);
    var d0 = ENTRA * k, d1 = d0 + DESCE * k, u0 = Math.max(d1 + QD, fim - SOBE * k);
    return {d0: d0, d1: d1, u0: u0, fim: Math.max(fim, u0 + QD), passos: PASSOS.map(function (f) { return d1 + (u0 - d1) * f; })};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["corpo-palavras"] = function (p, inicio, duracao) {
    var T = tempos(duracao), s = [[inicio + T.d0, "desce.wav"]];
    T.passos.forEach(function (t) { s.push([inicio + t, "tique.wav"]); });
    s.push([inicio + T.u0, "sobe.wav"]);
    return s;
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function rgb(c) { return [1, 3, 5].map(function (i) { return parseInt(c.substr(i, 2), 16) / 255; }); }
  // o fundo sempre escuro: a página de letras só se lê no escuro
  function escuro(c) {
    var v = rgb(c), l = 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
    return l <= FUNDO_MAX ? c : "rgb(" + v.map(function (x) { return Math.round(x * FUNDO_MAX / l * 255); }).join(",") + ")";
  }

window.EFEITOS["corpo-palavras"] = function (el, p, inicio, duracao, tl) {
  var doc = el.ownerDocument, orig = el.querySelector(".original"), voce = el.querySelector(".voce"), sala = el.querySelector(".sala");
  if (!orig) return;
  var CHEIA = "position:absolute;left:0;top:0;width:" + W + "px;height:" + H + "px;";
  orig.style.cssText = CHEIA + "object-fit:cover;";
  if (!voce || !sala) { if (voce) voce.style.opacity = 0; if (sala) sala.style.opacity = 0; return; }
  var T = tempos(duracao), at = function (t) { return inicio + t; }, id = "cp" + Math.round(inicio * 1000);
  var fundo = escuro(hex(p.fundo, "#141414")), dest = hex(p.destaque, "#FFFFFF"), dv = rgb(dest);
  // a palavra acesa pega só a cor do destaque e fica com a luz da imagem; destaque sem cor: acende clara
  var acende = Math.max.apply(null, dv) - Math.min.apply(null, dv) < SEM_COR ? "lighten" : "color";
  var fam = '"' + (p._familia || "sans-serif") + '", sans-serif', peso = Math.min(PESO, p._peso || PESO);
  var cinza = Math.round(FANTASMA * 255);

  // a fala do quadro, em maiúsculas, com um pontinho entre as palavras (sem fala: só os pontinhos)
  var fala = (p._palavras || []).filter(function (w) { return w && String(w[0] || "").trim(); });
  var palavras = fala.map(function (w) { return String(w[0]).trim().toUpperCase(); });

  function div(pai, css) { var d = doc.createElement("div"); d.style.cssText = css; pai.appendChild(d); return d; }
  function no(pai, tag, a) { var e = doc.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); pai.appendChild(e); return e; }

  // o filtro que clareia os meios-tons dela (o rosto não estoura, a roupa escura aparece)
  var fi = no(no(no(el, "svg", {width: 0, height: 0, style: "position:absolute"}), "defs", {}), "filter",
              {id: id + "v", x: 0, y: 0, width: W, height: H, filterUnits: "userSpaceOnUse", "color-interpolation-filters": "sRGB"});
  var ct = no(fi, "feComponentTransfer", {});
  ["R", "G", "B"].forEach(function (c) { no(ct, "feFunc" + c, {type: "gamma", amplitude: 1, exponent: MEIOS_TONS, offset: 0}); });

  // as folhas: a página de letras (cortada na linha) por cima do vídeo dela
  var pagina = div(el, CHEIA + "overflow:hidden;clip-path:inset(0px 0px " + H + "px 0px)");
  var imagem = div(pagina, CHEIA + "isolation:isolate");
  imagem.appendChild(sala);
  sala.style.cssText = CHEIA + "object-fit:cover;filter:brightness(" + LUZ_SALA + ") saturate(0.8)";
  imagem.appendChild(voce);
  voce.style.cssText = CHEIA + "object-fit:cover;filter:url(#" + id + "v) contrast(" + CONTRASTE + ") saturate(" + SATURA + ")";
  var molde = div(imagem, CHEIA + "overflow:hidden;mix-blend-mode:multiply;background:rgb(" + cinza + "," + cinza + "," + cinza + ")");
  div(imagem, CHEIA + "mix-blend-mode:lighten;background:" + fundo);
  var acesas = div(imagem, CHEIA + "overflow:hidden;mix-blend-mode:" + acende);

  // cada tamanho: o mesmo texto duas vezes, no mesmo lugar: o molde (letras brancas) e as acesas (só a palavra falada,
  // na cor de destaque, que pega só a cor e fica com a luz do que está embaixo). Texto que chega pra cobrir a tela e o tanto
  // que ele sobe enquanto aquele tamanho aparece (cada tamanho começa a subir quando aparece: nada de linhas que nunca se veem)
  var grades = [], porPalavra = palavras.map(function () { return []; });
  TAMANHOS.forEach(function (fs, i) {
    var de = i ? T.passos[i - 1] : 0, ate = i < T.passos.length ? T.passos[i] : T.fim;
    var lh = Math.round(fs * ENTRELINHA), sobe = Math.floor(Math.round((ate - de) * 30) / SOBE_UMA[i]);
    var linhas = Math.ceil(H / lh) + sobe + 2, porLinha = Math.ceil((W + 2 * SOBRA) / (fs * 0.5));
    var css = "position:absolute;left:" + (-SOBRA) + "px;top:0;width:" + (W + 2 * SOBRA) + "px;font-family:" + fam + ";font-weight:" + peso +
              ";font-size:" + fs + "px;line-height:" + lh + "px;word-break:break-all;white-space:normal;letter-spacing:0;opacity:" + (i ? 0 : 1);
    var m = div(molde, css + ";color:#fff"), a = div(acesas, css + ";color:transparent");
    var precisa = linhas * porLinha, n = 0, txt = "";
    if (!palavras.length) { while (txt.length < precisa) txt += "·"; m.textContent = txt; }
    else {
      while (n < precisa) {
        for (var j = 0; j < palavras.length; j++) {
          var w = palavras[j], s = doc.createElement("span");
          s.textContent = w; s.style.cssText = "color:" + dest + ";opacity:0";
          a.appendChild(s); a.appendChild(doc.createTextNode("·"));
          porPalavra[j].push(s);
          txt += w + "·"; n += w.length + 1;
        }
      }
      m.textContent = txt;
    }
    grades.push([m, a]);
    // o texto sobe uma linha a cada SOBE_UMA quadros (aos saltos, como um texto rolando); ela fica parada
    if (sobe > 0) tl.fromTo([m, a], {y: 0}, {y: -sobe * lh, duration: sobe * SOBE_UMA[i] * QD, ease: "steps(" + sobe + ")"}, at(de));
  });

  // a linha
  var linha = div(el, "position:absolute;left:0;top:" + (-LINHA / 2) + "px;width:" + W + "px;height:" + LINHA + "px;background:" + dest +
                      ";box-shadow:0 0 " + BRILHO_LINHA + "px " + Math.round(BRILHO_LINHA / 4) + "px " + dest + ";opacity:0");

  // o movimento: a linha desce e a página aparece acima dela; as letras diminuem nos passos; a linha sobe e o vídeo
  // dela volta inteiro, um quadro antes do corte
  var desce = T.d1 - T.d0, sobeT = T.fim - T.u0;
  tl.fromTo(pagina, {clipPath: "inset(0px 0px " + H + "px 0px)"}, {clipPath: "inset(0px 0px 0px 0px)", duration: desce, ease: "power1.inOut"}, at(T.d0));
  tl.fromTo(linha, {y: 0}, {y: H, duration: desce, ease: "power1.inOut"}, at(T.d0));
  tl.fromTo(linha, {opacity: 0}, {opacity: 1, duration: QD, ease: "none"}, at(T.d0));
  tl.to(linha, {opacity: 0, duration: QD, ease: "none"}, at(T.d1));
  T.passos.forEach(function (t, k) {
    tl.fromTo(grades[k], {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, at(t));
    tl.fromTo(grades[k + 1], {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(t));
  });
  tl.fromTo(pagina, {clipPath: "inset(0px 0px 0px 0px)"}, {clipPath: "inset(0px 0px " + H + "px 0px)", duration: sobeT, ease: "power2.in",
                                                            immediateRender: false}, at(T.u0));
  tl.fromTo(linha, {y: H}, {y: 0, duration: sobeT, ease: "power2.in", immediateRender: false}, at(T.u0));
  tl.fromTo(linha, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(T.u0));
  tl.to(linha, {opacity: 0, duration: QD, ease: "none"}, at(T.fim));

  // a palavra falada acende em todo lugar em que aparece, na hora em que ela fala
  fala.forEach(function (w, j) {
    var a = Math.max(0, +w[1] || 0), b = Math.max(+w[2] || 0, a + ACESA);
    if (!porPalavra[j].length || a >= T.fim) return;
    tl.fromTo(porPalavra[j], {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, at(a));
    tl.to(porPalavra[j], {opacity: 0, duration: QD, ease: "none"}, at(Math.min(b, T.fim)));
  });
};
})();
