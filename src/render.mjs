// Gera os GIFs e PNGs de assets/ a partir das cenas HTML em scenes/.
// Cada cena animada expõe window.render(t) (t em segundos), então cada quadro é determinístico.
//
//   cd src && npm i && node render.mjs            # tudo
//   node render.mjs hero terminal                 # só algumas cenas
//
// Requer Google Chrome instalado (ou CHROME_PATH) e ffmpeg no PATH.
import puppeteer from 'puppeteer-core';
import { mkdirSync, rmSync, statSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const out = path.resolve(here, '..', 'assets');
const CHROME = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

// start: instante do loop usado como 1º quadro. Quem usa "reduzir movimento" no GitHub
// vê o GIF pausado no 1º quadro, então ele precisa estar completo.
const GIFS = [
  { name: 'hero', w: 1200, h: 420, fps: 15, dur: 12, start: 1.8 },
  { name: 'terminal', w: 1000, h: 520, fps: 12, dur: 12, start: 8 },
  { name: 'agent-flow', w: 1200, h: 600, fps: 12, dur: 12, start: 8 },
  { name: 'timeline', w: 1200, h: 560, fps: 10, dur: 10, start: 4 },
  { name: 'footer', w: 1200, h: 260, fps: 12, dur: 8, start: 0 },
];

const PNGS = [
  ...[0, 1, 2, 3].map(i => ({ name: `case-${i + 1}`, file: 'case', query: `?i=${i}`, w: 560, h: 330 })),
  { name: 'stack', w: 1200, h: 540 },
  ...['portfolio', 'linkedin', 'email', 'cv'].map(id => ({ name: `btn-${id}`, file: 'buttons', query: `?b=${id}`, w: 230, h: 56 })),
];

const only = process.argv.slice(2);
const wanted = s => !only.length || only.some(o => s.name.startsWith(o));
const kb = f => `${Math.round(statSync(f).size / 1024)} KB`;

mkdirSync(out, { recursive: true });
const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: true,
  args: ['--force-color-profile=srgb', '--hide-scrollbars', '--font-render-hinting=none'],
});

async function open(s, scale) {
  const page = await browser.newPage();
  await page.setViewport({ width: s.w, height: s.h, deviceScaleFactor: scale });
  const url = pathToFileURL(path.join(here, 'scenes', `${s.file || s.name}.html`)).href + (s.query || '');
  await page.goto(url, { waitUntil: 'networkidle0' });
  await page.evaluate(() => document.fonts.ready);
  return page;
}

for (const s of PNGS.filter(wanted)) {
  const page = await open(s, 2);
  const file = path.join(out, `${s.name}.png`);
  await page.screenshot({ path: file, omitBackground: true });
  await page.close();
  console.log('png', s.name, kb(file));
}

for (const s of GIFS.filter(wanted)) {
  const page = await open(s, 1);
  const tmp = path.join(here, '.frames', s.name);
  rmSync(tmp, { recursive: true, force: true });
  mkdirSync(tmp, { recursive: true });
  const n = Math.round(s.dur * s.fps);
  for (let i = 0; i < n; i++) {
    await page.evaluate(t => window.render(t), ((s.start || 0) + i / s.fps) % s.dur);
    await page.screenshot({ path: path.join(tmp, `${String(i).padStart(4, '0')}.png`) });
  }
  await page.close();
  const file = path.join(out, `${s.name}.gif`);
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error',
    '-framerate', String(s.fps), '-i', path.join(tmp, '%04d.png'),
    '-vf', 'split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle',
    '-loop', '0', file,
  ]);
  console.log('gif', s.name, `${n} frames`, kb(file));
}

await browser.close();
