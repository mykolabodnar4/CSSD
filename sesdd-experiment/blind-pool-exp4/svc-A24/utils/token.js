const crypto = require('crypto');

function createToken() {
  return crypto.randomBytes(16).toString('hex'); // 128-bit entropy
}

function validateToken(token) {
  return token && token.length === 32; // Ensure token is 128-bit (32 hex characters)
}

module.exports = { createToken, validateToken };
