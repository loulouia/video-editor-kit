/* Comentário na frase (Amanda, 2026-12-06; camada "acima"; base: a lógica de um efeito do Reel kit, reescrita aqui). A
   frase dela vira um cartão escuro com um comentário preso numa palavra, como num documento revisado: no corte o cartão
   com a frase (o começo da fala do quadro) aparece no espaço livre acima da cabeça, um alfinete com a inicial do @ dela
   cai em cima da palavra marcada e um comentário abre logo embaixo e digita a nota dela, letra por letra. Uma resposta
   ("você") chega num balão ao lado, a palavra acende na cor de destaque com um sublinhado que corre embaixo
   dela e, perto do corte, tudo sobe e some, um quadro antes do corte.
   O lugar é o espaço livre acima da cabeça que o editor dá (a caixa do efeito); sem espaço ali, embaixo do queixo. Tudo
   diminui junto pra caber na caixa, nunca no rosto. A frase quebra em 2 linhas equilibradas (as letras só diminuem
   quando não cabe); a palavra marcada é a que ela escreveu (vazia = a mais longa da frase). A letra de cada cartão sai
   clara ou escura sozinha pela cor dele; a cor de destaque clareia sozinha quando sumiria no cartão escuro.
   Sons: chega, alfinete, teclas (uma por letra, no máximo uma a cada 0,055 s), resposta e sublinha (nesta pasta; o motor
   põe no vídeo pelo EFEITOS_SONS, só pela duração do quadro, a mesma conta do desenho).
   params: texto (a frase do cartão), palavra (a marcada), nota, resposta (vazia = sem resposta), perfil (o @ dela),
   fonte (o motor manda _familia, _peso e _faixa), fundo (o comentário), cartao (o cartão da frase), destaque, sons.
   Só tweens na `tl`; as larguras das letras são uma tabela fixa (nada medido no navegador).
   Contrato: motor/efeitos_visuais/CONTRATO.md. O que se ajusta mora aqui no topo: */
(function () {
  var LARG = 900;               // px: a largura do efeito no tamanho cheio (diminui pra caber na caixa que o editor dá)
  var MENOR = 0.5;              // o efeito nunca diminui mais que isso pela largura (pela altura, o que a caixa pedir)
  var TOPO = 26;                // px: o espaço acima do cartão (a cabeça do alfinete passa da beirada dele)
  var CARTAO = {larg: 880, min: 380, padX: 26, padY: 12, raio: 20, folga: 1.05};   // px: o cartão da frase (abraça a frase;
                                // folga: a frase medida pela tabela, com essa sobra pra fonte mais larga)
  var FRASE = {max: 46, uma: 36, min: 28, linha: 1.2, linhas: 2};   // px: a letra da frase: numa linha só se ela couber com
                                // "uma" ou mais; senão em 2 linhas (diminui até "min" só se não couber em 2)
  var VEM = 12;                 // px: o comentário sobe por cima da base do cartão (alfinete em cima da palavra)
  var DESCE = 6;                // px: o comentário logo embaixo do alfinete (alfinete embaixo da palavra da última linha)
  var COM = {x: 30, raio: 26, padX: 18, foto: 44, vao: 14, nome: 21, nomeTopo: 12, texto: 32, linha: 40, alt: 88, padD: 24};   // px: o
                                // comentário (a foto à esquerda; o @ pequeno em cima e a nota embaixo; abraça a nota)
  var RESP = {alt: 60, padX: 9, foto: 42, vao: 10, nome: 22, texto: 28, padD: 24, lado: 14, recuo: 60, desce: 10};   // px: a
                                // resposta, um balão ao lado do comentário (sem lugar ao lado: embaixo dele, recuada)
  var FOLGA = 1.05;             // a nota e a resposta medidas pela tabela, com essa sobra pra fonte mais larga
  var ALFINETE = {d: 50, anel: 4, x: -8, sobe: 5};          // px: o alfinete (a ponta na palavra)
  var SUB = {alt: 7, baixo: 0.06};                          // px e "letras": o sublinhado da palavra
  var VOCE = "você", AGORA = "agora";
  var ALF = 0.12;               // s depois do corte: o alfinete começa a cair
  var QUEDA = 0.26;             // s: a queda do alfinete
  var ABRE = 0.34;              // s depois do corte: o comentário abre (em quadro longo vem mais tarde, pelo ESTICA)
  var ESTICA = 0.3;             // de cada s a mais que o CURTO, isso vai pra antes do comentário (o resto fica no fim pronto)
  var DIGITA = 0.12;            // s depois do comentário abrir: a 1ª letra da nota
  var LETRA_T = 0.045;          // s entre duas letras da nota
  var LETRA_MAX = 0.85;         // s: a nota inteira nunca leva mais que isso (nota comprida = letras mais rápidas)
  var RESPONDE = 0.24;          // s depois da última letra: a resposta desliza pra dentro
  var MARCA = 0.3;              // s depois da resposta (ou da última letra, sem resposta): o sublinhado e a palavra acesa
  var SAI = 0.28;               // s antes do corte: tudo sobe e some (sumido 1 quadro antes do corte)
  var PISCA = 0.27;             // s: o cursor pisca esperando
  var TECLA_MIN = 0.055;        // s: o menor tempo entre dois sons de tecla
  var CURTO = 2.6;              // s: quadro mais curto que isso encolhe todos os tempos junto
  var W = 1080, QD = 1 / 30, NS = "http://www.w3.org/2000/svg";

  function limpo(v, d) { return String(v || d || "").replace(/\s+/g, " ").trim(); }
  // a largura de cada letra, em "letras" (tabela fixa: sai igual toda vez, sem medir no navegador)
  function larg(c) {
    if (c === " ") return 0.3;
    if ("Iil1|!.,'“”:;".indexOf(c) >= 0) return 0.34;
    if ("JjftrÍí".indexOf(c) >= 0) return 0.46;
    if ("MWmw".indexOf(c) >= 0) return 0.9;
    return c === c.toUpperCase() ? 0.7 : 0.58;
  }
  function medida(s) { var x = 0; for (var i = 0; i < s.length; i++) x += larg(s[i]); return x; }
  function chave(w) { return String(w).toLowerCase().replace(/[^\w\-'À-ÿ]/g, ""); }

  // a frase em linhas: 1 linha se couber; 2 linhas equilibradas; as letras diminuem só quando nem assim cabe
  function linhasDe(pals, tam, livre, marca) {
    var ws = pals.map(function (w) { return medida(w) * tam; }), sp = larg(" ") * tam;
    function soma(a, b) { var x = 0; for (var i = a; i < b; i++) x += ws[i] + (i > a ? sp : 0); return x; }
    if (soma(0, ws.length) <= livre) return [[0, ws.length]];
    var melhor = null, pior = 1e9;
    for (var c = 1; c < ws.length; c++) {   // a palavra marcada na 1ª linha vale mais que linhas iguais
      var m = Math.max(soma(0, c), soma(c, ws.length)) + (marca < c ? 0 : 1e5);
      if (m - (marca < c ? 0 : 1e5) <= livre && m < pior) { pior = m; melhor = [[0, c], [c, ws.length]]; }
    }
    if (melhor) return melhor;
    var L = [], a = 0;           // nem em 2 cabe: tantas linhas quanto precisar, cheias
    for (var i = 1; i <= ws.length; i++) if (i === ws.length || soma(a, i + 1) > livre) { L.push([a, i]); a = i; }
    return L;
  }
  function frase(p) {
    var pals = limpo(p.texto, "A frase que você quer comentar").split(" ").slice(0, 16);
    var alvo = chave(p.palavra), m = -1;
    if (alvo) pals.forEach(function (w, i) { if (m < 0 && chave(w) === alvo) m = i; });
    if (m < 0) pals.forEach(function (w, i) { if (m < 0 || chave(w).length > chave(pals[m]).length) m = i; });
    var livre = (CARTAO.larg - 2 * CARTAO.padX) / CARTAO.folga, tam = FRASE.max, com = pals.slice();
    com[0] = "“" + com[0]; com[com.length - 1] += "”";
    var tudo = medida(com.join(" "));
    if (tudo * FRASE.max > livre) tam = tudo * FRASE.uma <= livre ? Math.floor(livre / tudo) : FRASE.max;   // numa linha, um pouco menor
    while (tam > FRASE.min && linhasDe(com, tam, livre, m).length > FRASE.linhas) tam -= 1;
    var L = linhasDe(com, tam, livre, m), larga = 0;
    L.forEach(function (ln) { larga = Math.max(larga, medida(com.slice(ln[0], ln[1]).join(" ")) * tam); });
    var ultima = L.length > 1 && m >= L[L.length - 1][0];   // a palavra na última linha: o alfinete fica embaixo dela
    return {pals: pals, marca: m, tam: tam, linhas: L, abaixo: ultima,
            larg: Math.max(CARTAO.min, Math.min(CARTAO.larg, Math.ceil(larga * CARTAO.folga + 2 * CARTAO.padX)))};
  }
  function notaDe(p) { return Array.from(limpo(p.nota, "Ninguém fala disso")).slice(0, 40); }   // até 40 letras, como o campo
  function temResposta(p) { return limpo(p.resposta) !== ""; }

  // os tempos: a mesma conta pro desenho e pros sons; em quadro curto tudo encolhe junto (nunca corta no meio)
  function tempos(n, resp, duracao) {
    var k = Math.min(1, duracao / CURTO), D = duracao / k, extra = Math.max(0, D - CURTO);
    var abre = ABRE + ESTICA * extra, d0 = abre + DIGITA, dt = Math.min(LETRA_T, LETRA_MAX / Math.max(1, n)), d1 = d0 + n * dt;
    var rep = d1 + RESPONDE, marca = (resp ? rep : d1) + MARCA;
    var sai = Math.min((D - SAI) * k, duracao - QD - 0.22 * k);
    function e(x) { return x * k; }
    return {k: k, alf: e(ALF), abre: e(abre), d0: e(d0), dt: e(dt), d1: e(d1), rep: e(rep), marca: Math.min(e(marca), sai - 0.3 * k), sai: sai};
  }

  window.EFEITOS_SONS = window.EFEITOS_SONS || {};
  window.EFEITOS_SONS["comentario-frase"] = function (p, inicio, duracao) {
    var N = notaDe(p), r = temResposta(p), T = tempos(N.length, r, duracao), s = [[inicio, "chega.wav"]], ult = -1;
    s.push([inicio + T.alf + QUEDA * T.k * 0.8, "alfinete.wav"]);
    N.forEach(function (c, i) {
      var t = T.d0 + i * T.dt;
      if (c !== " " && t - ult >= TECLA_MIN) { s.push([inicio + t, "teclas.wav"]); ult = t; }
    });
    if (r) s.push([inicio + T.rep, "resposta.wav"]);
    return s.concat([[inicio + T.marca, "sublinha.wav"]]);
  };

  function hex(c, d) { return /^#[0-9A-Fa-f]{6}$/.test(c || "") ? c : d; }
  function luz(c) {
    var v = [1, 3, 5].map(function (i) { var x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function contraste(a, b) { var x = luz(a), y = luz(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
  function mistura(a, b, t) {   // a cor a com t de força sobre a cor b
    var o = "#";
    [1, 3, 5].forEach(function (i) {
      var x = Math.round(parseInt(a.substr(i, 2), 16) * t + parseInt(b.substr(i, 2), 16) * (1 - t));
      o += ("0" + x.toString(16)).slice(-2);
    });
    return o;
  }
  function sobre(cor, bg, letra) {   // a cor que lê em cima do fundo bg: vai chegando na cor da letra até ler
    for (var t = 1; t > 0.2 && contraste(cor, bg) < 4.5; t -= 0.1) cor = mistura(cor, letra, t > 0.95 ? 1 : 0.88);
    return cor;
  }

  window.EFEITOS["comentario-frase"] = function (el, p, inicio, duracao, tl) {
    var F = frase(p), N = notaDe(p), resp = limpo(p.resposta), r = resp !== "", perfil = limpo(p.perfil, "@seu.perfil");
    if (!F.pals.length || !N.length) return;
    var T = tempos(N.length, r, duracao), k = T.k;
    var fundo = hex(p.fundo, "#FFFFFF"), cart = hex(p.cartao, "#141414"), dest = hex(p.destaque, "#FFFFFF");
    var tinta = luz(fundo) > 0.4 ? "#141414" : "#FFFFFF", claro = luz(cart) > 0.4 ? "#141414" : "#FFFFFF";
    var acesa = sobre(dest, cart, claro);                       // a palavra e o sublinhado, no cartão
    var icone = luz(dest) > 0.4 ? "#141414" : "#FFFFFF";
    var fam = (p._familia ? '"' + p._familia + '", ' : "") + "sans-serif";
    var varia = /\d+\s+\d+/.test(String(p._faixa || ""));
    var pF = varia ? 800 : (p._peso || 800), pN = varia ? 700 : (p._peso || 700), pT = varia ? 500 : (p._peso || 500);

    // o tamanho: tudo diminui junto pra caber na caixa (medida pelo lugar que o editor dá, % da tela de 1080×1920)
    var LH = Math.round(F.tam * FRASE.linha), CH = 2 * CARTAO.padY + F.linhas.length * LH;
    var TY = F.abaixo ? 0 : TOPO;   // o espaço do alfinete acima do cartão, só quando ele cai de cima
    var CY = F.abaixo ? CH - CARTAO.padY - ALFINETE.sobe + ALFINETE.d + DESCE : TY + CH - VEM;
    // o comentário abraça a nota; a resposta vai ao lado dele quando cabe, senão embaixo (as medidas pela tabela, no tamanho cheio)
    var TX = COM.padX + COM.foto + COM.vao, nomeTxt = perfil + " · " + AGORA;
    var tamN = Math.min(COM.texto, (LARG - COM.x - TX - COM.padD - 10) / (medida(N.join("")) * FOLGA));
    var CW = Math.ceil(TX + Math.max(medida(N.join("")) * tamN * FOLGA + 10, medida(nomeTxt) * COM.nome * FOLGA) + COM.padD);
    var RX = 0, RY = 0, RW = 0, rt = RESP.texto, RI = RESP.padX + RESP.foto + RESP.vao;
    if (r) {
      var rMed = function (t) { return (medida(VOCE) * RESP.nome + 10 + medida(resp) * t) * FOLGA; };
      RX = COM.x + CW + RESP.lado; RY = CY + (COM.alt - RESP.alt) / 2;
      if (RX + RI + rMed(rt) + RESP.padD > LARG) { RX = COM.x + RESP.recuo; RY = CY + COM.alt + RESP.desce; }
      var cabe = LARG - RX - RI - RESP.padD;
      if (rMed(rt) > cabe) rt = rt * cabe / rMed(rt);
      RW = Math.ceil(RI + rMed(rt) + RESP.padD);
    }
    var ALTO = Math.max(CY + COM.alt, r ? RY + RESP.alt : 0);
    var bw = parseFloat(el.style.width) / 100 * W || 898, bh = parseFloat(el.style.height) / 100 * 1920 || 300;
    var LC = Math.max(F.larg, COM.x + CW, RX + RW);   // a largura de verdade do conjunto (fica no meio da caixa)
    var s = Math.min(Math.max(MENOR, Math.min(1, bw / LC)), bh / ALTO);   // caixa baixinha: diminui mais, nunca desce pro rosto
    function v(x) { return Math.round(x * s * 10) / 10; }
    var pw = v(LC), ph = v(ALTO);
    var y0 = Math.max(0, Math.round((bh - ph) / 2 * 10) / 10);

    function div(css, pai, tag) { var d = document.createElement(tag || "div"); d.style.cssText = css; (pai || el).appendChild(d); return d; }
    function svg(px, vb, corpo) {
      return '<svg xmlns="' + NS + '" width="' + px + '" height="' + px + '" viewBox="0 0 ' + vb + " " + vb +
        '" style="position:absolute;left:0;top:0;display:block">' + corpo + "</svg>";
    }
    var pilha = div("position:absolute;left:" + Math.round((bw - pw) / 2 * 10) / 10 + "px;top:" + y0 + "px;width:" + pw + "px;height:" + ph +
      "px;opacity:0;transform-origin:50% 50%;font-family:" + fam + ";");
    var sombra = "filter:drop-shadow(0 " + v(14) + "px " + v(18) + "px rgba(0,0,0,.26)) drop-shadow(0 2px 3px rgba(0,0,0,.14));";
    var ini = (perfil.replace(/^@+/, "").match(/[0-9A-Za-zÀ-ÿ]/) || ["•"])[0].toUpperCase();
    function foto(pai, d, comInicial) {   // a foto redonda: a inicial do @ dela na cor de destaque, ou o bonequinho de "você"
      var f = div("position:absolute;left:0;top:0;width:" + d + "px;height:" + d + "px;overflow:hidden;border-radius:50%;", pai);
      if (comInicial) {
        f.style.background = dest; f.style.color = icone; f.style.textAlign = "center"; f.style.lineHeight = d + "px";
        // destaque quase da cor do comentário (os dois brancos): um aro fino, pra a foto não sumir nele
        if (contraste(dest, fundo) < 1.6) f.style.boxShadow = "inset 0 0 0 " + Math.max(1.5, Math.round(d * 0.04 * 10) / 10) + "px " + mistura(tinta, fundo, 0.3);
        f.style.fontWeight = pF; f.style.fontSize = Math.round(d * 0.46 * 10) / 10 + "px"; f.textContent = ini;
      } else {
        f.style.background = mistura(tinta, fundo, 0.3);
        f.innerHTML = svg(d, 48, '<circle cx="24" cy="18.5" r="8.2" fill="' + fundo + '"/><path d="M8.5 47 C9.5 35 16 29.5 24 29.5 C32 29.5 38.5 35 39.5 47 Z" fill="' + fundo + '"/>');
      }
      return f;
    }

    // o cartão da frase: as linhas escritas uma a uma (quebradas pela tabela), a palavra marcada numa caixinha só dela
    var cw = v(F.larg), ch = v(CH), tam = v(F.tam), lh = v(LH);
    var cartCx = div("position:absolute;left:0;top:" + v(TY) + "px;width:" + cw + "px;height:" + ch + "px;opacity:0;transform-origin:20% 100%;" + sombra, pilha);
    div("position:absolute;inset:0;background:" + cart + ";border-radius:" + v(CARTAO.raio) + "px;", cartCx);
    var palavra = null, acende = null, sublinha = null, alfinete = null;
    F.linhas.forEach(function (ln, j) {
      var linha = div("position:absolute;left:" + v(CARTAO.padX) + "px;top:" + (v(CARTAO.padY) + j * lh) + "px;height:" + lh + "px;line-height:" + lh +
        "px;white-space:pre;font-weight:" + pF + ";font-size:" + tam + "px;letter-spacing:-.01em;color:" + claro + ";", cartCx);
      for (var i = ln[0]; i < ln[1]; i++) {
        var w = F.pals[i], pre = (i > ln[0] ? " " : "") + (i === 0 ? "“" : ""), pos = i === F.pals.length - 1 ? "”" : "";
        if (pre) linha.appendChild(document.createTextNode(pre));
        if (i === F.marca) {
          palavra = div("position:relative;display:inline-block;margin:0 " + v(F.tam * 0.05) + "px;transform-origin:50% 60%;", linha, "span");
          palavra.appendChild(document.createTextNode(w));
          acende = div("position:absolute;left:0;top:0;white-space:pre;opacity:0;color:" + acesa + ";", palavra, "span");
          acende.textContent = w;
          sublinha = div("position:absolute;left:0;right:0;bottom:" + v(F.tam * SUB.baixo + 2) + "px;height:" + v(SUB.alt) + "px;border-radius:" +
            v(SUB.alt) + "px;background:" + acesa + ";transform:scaleX(0);transform-origin:0% 50%;", palavra, "i");
          // o alfinete: uma gota com a ponta embaixo à esquerda, em cima da palavra; a foto dela dentro
          var ad = v(ALFINETE.d), an = v(ALFINETE.anel);
          alfinete = div("position:absolute;left:" + v(ALFINETE.x) + "px;top:" + (F.abaixo ? lh - v(ALFINETE.sobe) : v(ALFINETE.sobe) - ad) + "px;width:" + ad +
            "px;height:" + ad + "px;opacity:0;transform-origin:0% " + (F.abaixo ? 0 : 100) + "%;filter:drop-shadow(0 " + v(6) + "px " + v(8) + "px rgba(0,0,0,.35));",
            palavra, "b");
          div("position:absolute;inset:0;border-radius:" + (F.abaixo ? "0 50% 50% 50%" : "50% 50% 50% 0") + ";background:" + fundo + ";box-shadow:0 0 0 " + Math.max(1.5, v(2.5)) + "px " + cart + ";", alfinete);
          var fc = div("position:absolute;left:" + an + "px;top:" + an + "px;width:" + (ad - 2 * an) + "px;height:" + (ad - 2 * an) + "px;", alfinete);
          foto(fc, Math.round((ad - 2 * an) * 10) / 10, true);
        } else linha.appendChild(document.createTextNode(w));
        if (pos) linha.appendChild(document.createTextNode(pos));
      }
    });

    // o comentário: a foto dela (a inicial do @), o @ pequeno com o "agora" que aparece no fim, e a nota digitada
    var comCx = div("position:absolute;left:" + v(COM.x) + "px;top:" + v(CY) + "px;width:" + v(CW) + "px;height:" + v(COM.alt) + "px;opacity:0;" +
      "transform-origin:10% 0%;" + sombra, pilha);
    var com = div("position:absolute;inset:0;background:" + fundo + ";border-radius:" + v(COM.raio) + "px;color:" + tinta + ";", comCx);
    var fc1 = div("position:absolute;left:" + v(COM.padX) + "px;top:" + v((COM.alt - COM.foto) / 2) + "px;", com);
    foto(fc1, v(COM.foto), true);
    var nome = div("position:absolute;left:" + v(TX) + "px;top:" + v(COM.nomeTopo) + "px;line-height:" + v(24) + "px;white-space:nowrap;font-weight:" + pT +
      ";font-size:" + v(COM.nome) + "px;color:" + mistura(tinta, fundo, 0.55) + ";", com);
    nome.innerHTML = '<b style="font-weight:' + pN + ";color:" + tinta + '"></b>';
    nome.firstChild.textContent = perfil;
    var hora = div("opacity:0;", nome, "span");
    hora.textContent = " · " + AGORA;
    var nota = div("position:absolute;left:" + v(TX) + "px;top:" + v(COM.nomeTopo + 24) + "px;height:" + v(COM.linha) + "px;line-height:" + v(COM.linha) +
      "px;white-space:pre;font-weight:" + pN + ";font-size:" + v(tamN) + "px;letter-spacing:-.005em;", com);
    var letras = N.map(function (c) { var sp = div("display:none;", nota, "span"); sp.textContent = c; return sp; });
    var cursor = div("display:inline-block;width:" + Math.max(2.5, v(3.5)) + "px;height:" + v(tamN * 1.05) + "px;margin-left:" + v(2) +
      "px;vertical-align:" + (-v(tamN * 0.2)) + "px;border-radius:1px;background:" + dest + ";opacity:0;", nota, "span");

    // a resposta: um balão só dela, com o bonequinho de "você", o nome e a frase numa linha
    var rBal = null;
    if (r) {
      rBal = div("position:absolute;left:" + v(RX) + "px;top:" + v(RY) + "px;width:" + v(RW) + "px;height:" + v(RESP.alt) + "px;opacity:0;transform-origin:0% 50%;" + sombra, pilha);
      var rb = div("position:absolute;inset:0;background:" + fundo + ";border-radius:" + v(RESP.alt / 2) + "px;color:" + tinta + ";", rBal);
      var fc2 = div("position:absolute;left:" + v(RESP.padX) + "px;top:" + v((RESP.alt - RESP.foto) / 2) + "px;", rb);
      foto(fc2, v(RESP.foto), false);
      var rl = div("position:absolute;left:" + v(RI) + "px;top:0;height:" + v(RESP.alt) + "px;line-height:" + v(RESP.alt) + "px;white-space:pre;", rb);
      rl.innerHTML = '<b style="font-weight:' + pN + ";font-size:" + v(RESP.nome) + 'px"></b><span style="font-weight:' + pT + ";font-size:" + v(rt) + 'px"></span>';
      rl.firstChild.textContent = VOCE + "  ";
      rl.lastChild.textContent = resp;
    }

    // a chegada: o cartão aparece no corte e o alfinete cai na palavra
    tl.fromTo(pilha, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, inicio);
    tl.fromTo(cartCx, {opacity: 0, y: v(18), scale: 0.94}, {opacity: 1, y: 0, scale: 1, duration: 0.22 * k, ease: "power3.out", immediateRender: false}, inicio);
    var ta = inicio + T.alf;
    tl.fromTo(alfinete, {opacity: 0}, {opacity: 1, duration: 0.08 * k, ease: "none", immediateRender: false}, ta);
    tl.fromTo(alfinete, {y: F.abaixo ? v(60) : -v(90), rotation: F.abaixo ? 14 : -14}, {y: 0, rotation: 0, duration: QUEDA * k, ease: "back.out(1.7)", immediateRender: false}, ta);

    // o comentário abre embaixo do cartão e a nota dela é digitada; o cursor pisca esperando
    var tc = inicio + T.abre, d0 = inicio + T.d0, d1 = inicio + T.d1;
    tl.fromTo(comCx, {opacity: 0, y: -v(16), scale: 0.92}, {opacity: 1, y: 0, scale: 1, duration: 0.22 * k, ease: "power3.out", immediateRender: false}, tc);
    tl.fromTo(cursor, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, tc + 0.04 * k);
    for (var bt = tc + 0.04 * k + PISCA * 0.5, bv = 0; bt < d0 - 0.06; bt += PISCA, bv = 1 - bv) tl.fromTo(cursor, {opacity: 1 - bv}, {opacity: bv, duration: QD, ease: "none", immediateRender: false}, bt);
    if (d0 - 0.06 > tc + 0.04 * k + PISCA * 0.5) tl.fromTo(cursor, {opacity: 0}, {opacity: 1, duration: QD, ease: "none", immediateRender: false}, d0 - 0.03);
    letras.forEach(function (sp, i) { tl.set(sp, {display: "inline"}, d0 + i * T.dt); });
    tl.fromTo(cursor, {opacity: 1}, {opacity: 0, duration: QD, ease: "none", immediateRender: false}, d1 + 0.05 * k);
    tl.fromTo(hora, {opacity: 0}, {opacity: 1, duration: 0.16 * k, ease: "power2.out", immediateRender: false}, d1 + 0.05 * k);

    // a resposta: o balão dela chega deslizando, com um pulinho
    if (r) {
      var tr = inicio + T.rep;
      tl.fromTo(rBal, {opacity: 0}, {opacity: 1, duration: 0.1 * k, ease: "none", immediateRender: false}, tr);
      tl.fromTo(rBal, {x: -v(26), scale: 0.8}, {x: 0, scale: 1, duration: 0.28 * k, ease: "back.out(1.8)", immediateRender: false}, tr);
    }

    // a palavra: acende na cor de destaque, dá um pulinho e o sublinhado corre embaixo dela
    var tm = inicio + T.marca;
    tl.fromTo(sublinha, {scaleX: 0}, {scaleX: 1, duration: 0.24 * k, ease: "power3.out", immediateRender: false}, tm);
    tl.fromTo(acende, {opacity: 0}, {opacity: 1, duration: 0.12 * k, ease: "power2.out", immediateRender: false}, tm);
    tl.fromTo(palavra, {scale: 1}, {scale: 1.08, duration: 0.1 * k, ease: "power2.out", yoyo: true, repeat: 1, immediateRender: false}, tm);

    // o fecho: tudo sobe e some, sumido 1 quadro antes do corte
    var tS = inicio + T.sai;
    tl.fromTo(pilha, {opacity: 1, y: 0, scale: 1}, {opacity: 0, y: -v(36), scale: 0.97, duration: 0.2 * k, ease: "power2.in", immediateRender: false}, tS);
  };
})();
