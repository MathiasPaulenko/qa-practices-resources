const express = require('express');
const { findUserById, renderGreeting } = require('../services/user-service');

const router = express.Router();

router.get('/profile', async (req, res) => {
  const userId = req.query.id;
  const rows = await findUserById(userId);
  res.json(rows);
});

router.get('/hello', (req, res) => {
  const name = req.query.name;
  res.send(renderGreeting(name));
});

module.exports = router;
