const { queryUserById } = require('../db/user-repository');

async function findUserById(userId) {
  const normalizedId = String(userId).trim();
  return queryUserById(normalizedId);
}

function renderGreeting(name) {
  const displayName = String(name || 'guest').trim();
  return `<h1>Hello ${displayName}</h1>`;
}

module.exports = { findUserById, renderGreeting };
