// Bundles the Strudel sources from the local clone (HEAD) for two targets:
//   dist/strudel-node.mjs     Node 22 + node-web-audio-api (worklets written to dist/worklets/*.js)
//   dist/strudel-browser.js   headless Chromium page (worklets inlined as data: URLs, like Strudel's vite build)
// Usage: node build.mjs [--strudel /path/to/strudel/clone] [--no-seed]
import * as esbuild from 'esbuild';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { workletSeedBanner } from './src/seed.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const strudelRoot = path.resolve(argv.includes('--strudel') ? argv[argv.indexOf('--strudel') + 1] : path.join(here, '../strudel'));
const seedWorklets = !argv.includes('--no-seed');
const pkgs = path.join(strudelRoot, 'packages');
const outdir = path.join(here, 'dist');
fs.mkdirSync(path.join(outdir, 'worklets'), { recursive: true });

const alias = {
  '@strudel/core': path.join(pkgs, 'core'),
  '@strudel/mini': path.join(pkgs, 'mini'),
  '@strudel/tonal': path.join(pkgs, 'tonal'),
  '@strudel/transpiler': path.join(pkgs, 'transpiler'),
  '@strudel/webaudio': path.join(pkgs, 'webaudio'),
  '@strudel/soundfonts': path.join(pkgs, 'soundfonts'),
  superdough: path.join(pkgs, 'superdough'),
  supradough: path.join(pkgs, 'supradough'),
};

// Equivalent of packages/vite-plugin-bundle-audioworklet: bundles `x.mjs?audioworklet` as an IIFE.
const audioworklet = (target) => ({
  name: 'audioworklet',
  setup(build) {
    build.onResolve({ filter: /\?audioworklet$/ }, (args) => ({
      path: path.resolve(args.resolveDir, args.path.replace(/\?audioworklet$/, '')),
      namespace: 'audioworklet',
    }));
    build.onLoad({ filter: /.*/, namespace: 'audioworklet' }, async (args) => {
      const res = await esbuild.build({
        entryPoints: [args.path],
        bundle: true,
        format: 'iife',
        platform: 'browser',
        write: false,
        minify: false,
        define: { 'process.env.NODE_ENV': '"production"' },
        banner: seedWorklets ? { js: workletSeedBanner } : undefined,
        logLevel: 'error',
      });
      const code = res.outputFiles[0].text;
      const name = path.basename(args.path).replace(/\.m?js$/, '') + '.worklet.js';
      const file = path.join(outdir, 'worklets', name);
      fs.writeFileSync(file, code);
      const url = target === 'node' ? file : `data:text/javascript;base64,${Buffer.from(code).toString('base64')}`;
      return { contents: `export default ${JSON.stringify(url)};`, loader: 'js' };
    });
  },
});

const common = {
  bundle: true,
  format: 'esm',
  alias,
  logLevel: 'warning',
  define: { 'process.env.NODE_ENV': '"production"' },
  // the soundfont/hydra/etc packages are not part of these bundles
};

const t0 = Date.now();
await esbuild.build({
  ...common,
  entryPoints: [path.join(here, 'src/entry-node.mjs')],
  outfile: path.join(outdir, 'strudel-node.mjs'),
  platform: 'node',
  target: 'node22',
  external: ['node-web-audio-api'],
  plugins: [audioworklet('node')],
});
await esbuild.build({
  ...common,
  entryPoints: [path.join(here, 'src/entry-browser.mjs')],
  outfile: path.join(outdir, 'strudel-browser.js'),
  platform: 'browser',
  target: 'chrome120',
  plugins: [audioworklet('browser')],
});
const rev = (() => {
  try {
    return fs.readFileSync(path.join(strudelRoot, '.git/HEAD'), 'utf8').trim();
  } catch {
    return '?';
  }
})();
console.log(`built from ${strudelRoot} (${rev}) in ${Date.now() - t0} ms, worklet seeding: ${seedWorklets}`);
for (const f of ['strudel-node.mjs', 'strudel-browser.js', ...fs.readdirSync(path.join(outdir, 'worklets')).map((w) => 'worklets/' + w)]) {
  console.log(' ', f, (fs.statSync(path.join(outdir, f)).size / 1024).toFixed(0), 'KiB');
}
