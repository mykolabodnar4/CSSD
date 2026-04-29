const crypto = require('crypto');

function createToken() {
  return crypto.randomBytes(16).toString('hex'); // 128-bit entropy
}

function validateToken(token) {
  return /^[0-9a-f]{32}$/.test(token); // Ensure token is a valid 32-character hex string
}

module.exports = { createToken, validateToken };
