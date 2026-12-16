// Separate config because migration probes intentionally fail under one runner.
module.exports = {
  testEnvironment: 'node',
  testMatch: ['<rootDir>/migration-probes/**/*.test.js'],
};
