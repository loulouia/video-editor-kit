/* MOVIMENTO DO TEXTO (Amanda, 2026-11-11; aprovado no protótipo): como a legenda, o gancho e as etiquetas entram e saem.
   Embutido pelo motor/gerar.py e pelo motor/gerar_layouts.py no index.html (HyperFrames), antes de registrar a timeline.
   Lê o modo em window.MV_MODO ("suave" | "palavra" | "maquina"; vazio = sem movimento, como antes) e as marcas do HTML:
     bloco:   [data-mv-bloco] com data-a (entra) e data-b (sai), data-fala="1" se cada palavra entra no tempo da fala
     palavra: .mvw dentro do bloco, com data-t (início da palavra falada), data-d (duração), data-n (letras), data-dest="1"
              (destaque); no modo máquina, cada .mvw tem um <i class="mvcur"> (o cursor) e o conteúdo a revelar em .mvx
   Tudo determinístico (só tweens na timeline `tl`), pra o render quadro a quadro sair igual à prévia.
   Só opacity/transform/filter/clipPath nos filhos dos clips (o HyperFrames cuida da visibilidade dos clips).
   Curvas: entrada "expo.out" (chega rápido e desliza longo até parar), saída esmaecendo e subindo de leve em 0,32 s. */
(function () {
  const modo = window.MV_MODO;
  if (!modo || typeof tl === "undefined") return;
  const SAI = 0.32;
  document.querySelectorAll("[data-mv-bloco]").forEach((bl) => {
    const a = +bl.dataset.a, b = +bl.dataset.b, fala = bl.dataset.fala === "1";
    const ws = [...bl.querySelectorAll(".mvw")];
    if (!ws.length || !(b > a)) return;
    // a SAÍDA vai num envoltório do bloco (outro elemento): o render pula pelo tempo, inclusive pra trás, e duas
    // animações na mesma palavra (entrada e saída) trocariam de ordem e a entrada "ressuscitaria" a palavra
    let sai = bl.querySelector(":scope > .mvsai");
    if (!sai) { sai = document.createElement("div"); sai.className = "mvsai"; sai.style.cssText = "position:absolute;inset:0;";
                while (bl.firstChild) sai.appendChild(bl.firstChild); bl.appendChild(sai); }
    const saida = (comY) => tl.fromTo(sai, Object.assign({ opacity: 1, filter: "blur(0px)" }, comY ? { y: 0 } : {}),
      Object.assign({ opacity: 0, filter: "blur(6px)", duration: SAI, ease: "expo.out", immediateRender: false }, comY ? { y: -12 } : {}),
      Math.max(a, b - SAI - 0.03));  // termina um tiquinho antes do fim do clip (o último quadro do clip ainda mostra o fim)
    const ini = (w, k) => (modo === "suave" && !fala ? a + k * 0.09 : Math.max(a, +w.dataset.t || a + k * 0.09));
    if (modo === "suave" || modo === "palavra") {
      ws.forEach((w, k) => {
        const dest = w.dataset.dest === "1", t0 = Math.max(a - 0.02, ini(w, k) - (modo === "palavra" ? 0.06 : 0.05));
        const de = modo === "suave" ? { opacity: 0, y: 30, filter: "blur(14px)" }
                                    : { opacity: 0, y: dest ? 34 : 22, scale: dest ? 0.9 : 0.96, filter: "blur(12px)" };
        // a entrada nunca passa do tempo que a palavra tem na tela antes da saída (mínimo 0,25 s)
        const cabe = Math.max(0.25, b - SAI - 0.05 - t0);
        const ate = { opacity: 1, y: 0, scale: 1, filter: "blur(0px)", ease: "expo.out",
                      duration: Math.min(cabe, modo === "suave" ? 0.9 : (dest ? 0.85 : 0.6)) };
        tl.set(w, de, Math.max(0, a - 0.001));                  // escondida desde o começo do bloco
        tl.fromTo(w, de, Object.assign({ immediateRender: false }, ate), t0);
      });
      saida(true);
    } else if (modo === "maquina") {
      ws.forEach((w, k) => {
        const x = w.querySelector(".mvx") || w, cur = w.querySelector(".mvcur");
        const n = Math.max(1, +w.dataset.n || 4), t0 = ini(w, k);
        // digita no ritmo da fala, mas nunca mais devagar que ~55 ms por letra (palavra curta não fica pela metade)
        const d = Math.max(0.12, Math.min(+w.dataset.d || 0.3, 0.055 * n + 0.05, Math.max(0.12, b - SAI - 0.05 - t0)));
        const prox = k + 1 < ws.length ? ini(ws[k + 1], k + 1) : b;
        tl.set(w, { opacity: 1 }, a);
        tl.fromTo(x, { clipPath: "inset(-30% 100% -30% 0%)" }, { clipPath: "inset(-30% 0% -30% 0%)", duration: Math.min(d, prox - t0), ease: `steps(${n})` }, t0);
        if (cur) {      // o cursor anda com transform (x), nunca com left: o HyperFrames recusa left (pula de pixel em pixel)
          const larg = w.offsetWidth || 0;
          tl.set(cur, { opacity: 0, x: 0 }, a);
          tl.set(cur, { opacity: 1 }, t0);
          tl.fromTo(cur, { x: 0 }, { x: larg, duration: Math.min(d, prox - t0), ease: `steps(${n})`, immediateRender: false }, t0);
          const parado = t0 + Math.min(d, prox - t0), fim = Math.min(prox, b);
          const piscas = Math.floor((fim - parado) / 0.23);
          if (piscas > 0) tl.to(cur, { opacity: 0, duration: 0.23, repeat: piscas - 1, yoyo: true, ease: "steps(1)" }, parado);
          tl.set(cur, { opacity: 0 }, fim);
        }
      });
      saida(false);
    }
  });
})();
