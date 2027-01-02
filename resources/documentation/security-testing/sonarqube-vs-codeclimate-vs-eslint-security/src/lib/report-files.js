const fs = require('node:fs');
const path = require('node:path');
const { exec } = require('node:child_process');

const REPORTS_DIR = path.join(process.cwd(), 'reports');

function readReport(filename) {
  return fs.readFileSync(path.join(REPORTS_DIR, filename), 'utf8');
}

function convertReport(filename, callback) {
  exec(`reports-convert ${filename}`, callback);
}

module.exports = { readReport, convertReport };
