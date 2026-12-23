import { defineConfig } from '@playwright/test';

// Edge on Windows, the Chromium of Playwright elsewhere. The built site runs at its public path.
export default defineConfig({
  testDir: 'tests', testMatch: 'browser.spec.js', timeout: process.env.CI ? 120_000 : 60_000, expect: { timeout: 10_000 }, fullyParallel: true, workers: process.env.CI ? 2 : 4, reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:18174/bamboo-flute-customizer/', viewport: { width: 1280, height: 850 },
    channel: process.platform === 'win32' ? 'msedge' : undefined,
    launchOptions: { args: ['--mute-audio', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }
  },
  webServer: { command: 'node tests/serve.js', url: 'http://127.0.0.1:18174/bamboo-flute-customizer/', reuseExistingServer: false }
});
