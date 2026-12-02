# Regras do tempo do vídeo: casos à parte (valem hoje)

Parte da área "Tempo do vídeo" (o principal: `tempo.md`). Aqui ficam as regras que não couberam lá. O porquê e as palavras dela: `motor/REGRAS-COMPLETAS.md` (as linhas "Tempo do vídeo" do fim).

## Pedaços no quadro exato (2026-12-01)
- As pontas de cada pedaço do vídeo cortado caem nos quadros da gravação (`cortes.py` → `_no_quadro`, no máximo meio quadro de diferença), pra imagem, som e conta (`to_final`, `para_bruto`) andarem juntos. Antes, cada emenda somava ao som um silêncio de até 1 quadro (a imagem espera o quadro inteiro acabar): no IMG_1252, 0,12 s em 23 emendas, e o corte das respirações, medido no vídeo cortado e levado pra gravação pela conta, comia o começo da palavra ("Numa", "clica", "Eu").
- Só nos vídeos novos ou já feitos assim (`timeline.json` → `quadro_exato`): um vídeo em andamento do jeito antigo continua igual, pra legenda não mudar de tempo depois de uma atualização.
- A taxa de quadros de cada gravação só serve pra isso (`_fps`): um caminho só pra toda gravação, como pede o "Simples primeiro" (`motor.md`).

## Cortar respiros e pausas: Sim / Não (aba Escolhas, 2026-12-02)
- Pergunta "Cortar respiros e pausas?" em todo estilo, uma vez por vídeo, logo depois da velocidade, na camada de cima: **Sim, fala corrida** (de fábrica: o corte do estilo, como sempre) · **Não, fala natural** (ficam os respiros e as pausas curtas; só os silêncios acima de 0,8 s saem, `config.PAUSA_NATURAL_S`, senão o vídeo teria buracos mortos). Vídeo sem a pergunta = Sim.
- Porta única `config.pausas_do_video(P)`, lida pelos três que cortam pausa: `energia.py --sugerir`, `cortar_pausas.py` (estilo pelo tom) e `respiros.py` (o limite e as pausas de efeito). Com Sim tudo sai igual a antes. O `plano.py <pj> visual` grava `projeto.json` → `"respiros": false` e o `cortes.py` anota o mesmo no `timeline.json`.
- **Mudou com o vídeo já cortado** (o normal: o corte sai enquanto ela escolhe): o `plano.py visual` avisa "REFAZER RESPIROS" e o `cortar_video.py <pj> respiros` deixa o vídeo como ela escolheu. Não → os intervalos cortados só por pausa ou respiro, curtos, voltam inteiros pela conta do devolver (`pausas_a_devolver`; cortes colados contam como um; nada encostado num corte de repetição ou do Ajuste fino volta), sem transcrever de novo; Sim → o `respiros.py --aplicar`. O `storyboard.py` recusa enquanto o vídeo cortado estiver do outro jeito.
