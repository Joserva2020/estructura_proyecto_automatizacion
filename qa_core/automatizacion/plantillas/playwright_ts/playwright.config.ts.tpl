import { config } from 'dotenv';
import { defineConfig, devices } from '@playwright/test';

config({ quiet: true });

export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    // La URL base se toma de .env (BASE_URL); si no existe, se usa la indicada al generar el proyecto.
    baseURL: process.env.BASE_URL || {{BASE_URL}},
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
