import { defineConfig } from 'cypress';

export default defineConfig({
  e2e: {
    specPattern: 'tests/cypress/**/*.cy.js',
    supportFile: false,
    video: process.env.ARTIFACTS === '1',
    videosFolder: 'artifacts/cypress/videos',
    screenshotsFolder: 'artifacts/cypress/screenshots',
    downloadsFolder: 'artifacts/cypress/downloads',
    defaultCommandTimeout: 10000,
    pageLoadTimeout: 30000,
    retries: 0,
    chromeWebSecurity: true,
    // The payment iframes use window.parent.postMessage; the default framebusting rewrite suppresses it.
    modifyObstructiveCode: false
  }
});
