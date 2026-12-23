import { createReadStream, existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { defineConfig } from 'vite';

// Finished files of the other folders that the page shows or links to: address on the site -> file in the repository.
const FILES = {
  'paper.pdf': 'paper/paper.pdf',
  'tuning-table.pdf': 'models/tuning-table.pdf',
  'manifold-licence.txt': 'node_modules/manifold-3d/LICENSE',
  ...Object.fromEntries([...'CDEFG'].map(k => [`models/dizi_${k}.glb`, `models/display/dizi_${k}.glb`])),
  ...Object.fromEntries([...'CDEFG'].flatMap(k => [`engraving_${k}.json`, `head_${k}.bin`]).map(f => [`models/${f}`, `models/display/${f}`]))
};

const files = {
  name: 'files',
  configureServer(server) {
    server.middlewares.use((req, res, next) => {
      const file = FILES[decodeURIComponent(req.url.split('?')[0]).slice(1)];
      if (file && existsSync(file)) createReadStream(file).pipe(res); else next();
    });
  },
  generateBundle() {
    for (const [fileName, file] of Object.entries(FILES)) this.emitFile({ type: 'asset', fileName, source: readFileSync(file) });
  }
};

// Relative addresses work on a local server and under the project path of GitHub Pages.
export default defineConfig({
  root: 'site', base: './', plugins: [files],
  server: { host: '127.0.0.1', port: 18173, strictPort: true },
  build: {
    outDir: '../dist', emptyOutDir: true, assetsInlineLimit: 0, chunkSizeWarningLimit: 900,
    rolldownOptions: { input: [resolve('site/index.html'), resolve('site/zh/index.html')] }
  }
});
