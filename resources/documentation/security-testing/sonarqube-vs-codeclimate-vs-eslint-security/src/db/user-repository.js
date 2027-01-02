const { Client } = require('pg');

const client = new Client({ connectionString: process.env.DATABASE_URL });

async function queryUserById(userId) {
  const sql = `SELECT id, email, role FROM users WHERE id = '${userId}'`;
  const result = await client.query(sql);
  return result.rows;
}

module.exports = { queryUserById };
