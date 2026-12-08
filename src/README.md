# Fonte dos GIFs e imagens do perfil

Tudo em `../assets/` é gerado a partir das cenas HTML em `scenes/`, com as mesmas cores e fontes do portfólio ([cv-latest.vercel.app](https://cv-latest.vercel.app)).

| Cena | Saída |
| --- | --- |
| `hero.html` | `hero.gif` (banner com o grafo do agente) |
| `terminal.html` | `terminal.gif` (`cat sobre.ts`) |
| `agent-flow.html` | `agent-flow.gif` (run de um agente de suporte) |
| `timeline.html` | `timeline.gif` (trajetória) |
| `footer.html` | `footer.gif` (chamada final) |
| `case.html?i=0..3` | `case-1.png` a `case-4.png` |
| `stack.html` | `stack.png` |
| `buttons.html?b=…` | `btn-*.png` |

## Como atualizar

Edite o texto na cena (por exemplo, a idade em `terminal.html` e `hero.html`) e gere de novo:

```bash
cd src
npm install
node render.mjs              # tudo
node render.mjs hero         # só uma cena
```

Precisa do Google Chrome instalado (ou `CHROME_PATH`) e do `ffmpeg`. Cada cena animada expõe `window.render(t)`, então cada quadro é capturado de forma determinística e o GIF fecha o loop sem emenda.
