# Identidade fixa do dashboard LOULOU Studios (Amanda, 2026-11-11)

Cópia protegida das imagens que o dashboard usa sempre, iguais pra todo mundo (clientes inclusive).
NUNCA mudar, trocar ou apagar sem pedido explícito da Amanda.

- `logo-loulou.png` — logo LOULOU Studios, canto de cima à esquerda
- `autora-amanda.png` — foto da Amanda com o nome em curva, canto de cima à direita
- `favicon.ico`, `favicon.png`, `apple-touch-icon.png` — o "L" do LOULOU no ícone da aba

Também fixos no código (`motor/video.html` e `motor/midias.html`): o nome da aba "LOULOU Studios | AI Editor",
o link do Instagram https://www.instagram.com/amandallourenco/ embaixo da foto e os links do favicon.

O `motor/inicio.py` confere tudo isso a cada sessão: se uma imagem sumir ou mudar em `motor/`, ele põe de volta
a cópia daqui sozinho; se o código perder alguma dessas peças, ele avisa o Claude pra restaurar.
