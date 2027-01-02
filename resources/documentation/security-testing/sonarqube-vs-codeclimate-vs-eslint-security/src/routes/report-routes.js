const express = require('express');
const { readReport } = require('../lib/report-files');
const { resolveSort } = require('../lib/sort-map');
const { evaluateFormula } = require('../lib/formulas');

const router = express.Router();

router.get('/download', (req, res) => {
  const contents = readReport(req.query.name);
  res.type('text/plain').send(contents);
});

router.get('/sorted', (req, res) => {
  const column = resolveSort(req.query.sort);
  res.json({ column });
});

router.post('/formula', (req, res) => {
  const total = evaluateFormula(req.body.expression);
  res.json({ total });
});

module.exports = router;
