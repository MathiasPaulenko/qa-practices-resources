const pluginSecurity = require('eslint-plugin-security');

module.exports = [
  {
    ignores: ['node_modules/**', 'results/**'],
  },
  {
    files: ['src/**/*.js', 'negative-control/**/*.js'],
    ...pluginSecurity.configs.recommended,
  },
];
