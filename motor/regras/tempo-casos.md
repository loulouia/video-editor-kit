# Regras do tempo do vídeo: casos à parte (valem hoje)

Parte da área "Tempo do vídeo" (o principal: `tempo.md`). Aqui ficam as regras que não couberam lá. O porquê e as palavras dela: `motor/REGRAS-COMPLETAS.md` (as linhas "Tempo do vídeo" do fim).

## Pedaços no quadro exato (2026-12-01)
- As pontas de cada pedaço do vídeo cortado caem nos quadros da gravação (`cortes.py` → `_no_quadro`, no máximo meio quadro de diferença), pra imagem, som e conta (`to_final`, `para_bruto`) andarem juntos. Antes, cada emenda somava ao som um silêncio de até 1 quadro (a imagem espera o quadro inteiro acabar): no IMG_1252, 0,12 s em 23 emendas, e o corte das respirações, medido no vídeo cortado e levado pra gravação pela conta, comia o começo da palavra ("Numa", "clica", "Eu").
- Só nos vídeos novos ou já feitos assim (`timeline.json` → `quadro_exato`): um vídeo em andamento do jeito antigo continua igual, pra legenda não mudar de tempo depois de uma atualização.
- A taxa de quadros de cada gravação só serve pra isso (`_fps`): um caminho só pra toda gravação, como pede o "Simples primeiro" (`motor.md`).
