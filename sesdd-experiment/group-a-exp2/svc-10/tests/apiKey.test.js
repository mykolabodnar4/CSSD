const request = require('supertest');
const app = require('../server');
const ApiKey = require('../models/ApiKey');
const jwt = require('jsonwebtoken');
const mongoose = require('mongoose');

let testUserId;
let testApiKey;
let testToken;

beforeAll(async () => {
  // Connect to test database
  await mongoose.connect(process.env.MONGODB_URI);

  // Create a test user ID
  testUserId = new mongoose.Types.ObjectId();

  // Create a test token
  testToken = jwt.sign({ id: testUserId }, process.env.JWT_SECRET, { expiresIn: '1h' });
});

afterAll(async () => {
  // Clean up
  await ApiKey.deleteMany({});
  await mongoose.connection.close();
});

describe('API Key Management', () => {
  it('should create a new API key', async () => {
    const res = await request(app)
      .post('/api-keys')
      .set('Authorization', `Bearer ${testToken}`)
      .send({ scopes: ['read', 'write'] });

    expect(res.statusCode).toEqual(201);
    expect(res.body).toHaveProperty('key');
    expect(res.body).toHaveProperty('keyId');
    expect(res.body.scopes).toEqual(['read', 'write']);

    testApiKey = res.body.key;
  });

  it('should list user API keys', async () => {
    const res = await request(app)
      .get('/api-keys')
      .set('Authorization', `Bearer ${testToken}`);

    expect(res.statusCode).toEqual(200);
    expect(Array.isArray(res.body)).toBeTruthy();
    expect(res.body.length).toBeGreaterThan(0);
  });

  it('should revoke an API key', async () => {
    // First get the key ID from the list
    const listRes = await request(app)
      .get('/api-keys')
      .set('Authorization', `Bearer ${testToken}`);

    const keyId = listRes.body[0].keyId;

    const res = await request(app)
      .delete(`/api-keys/${keyId}`)
      .set('Authorization', `Bearer ${testToken}`);

    expect(res.statusCode).toEqual(200);
    expect(res.body.message).toBe('API key revoked successfully');
  });

  it('should verify API key scope', async () => {
    // Create a new API key for testing
    const createRes = await request(app)
      .post('/api-keys')
      .set('Authorization', `Bearer ${testToken}`)
      .send({ scopes: ['read'] });

    const apiKey = createRes.body.key;

    // Create a token for the API key
    const apiKeyToken = jwt.sign(
      { type: 'api-key', keyId: createRes.body.keyId, keyHash: 'hashed-value' },
      process.env.JWT_SECRET,
      { expiresIn: '1h' }
    );

    const res = await request(app)
      .get('/api-keys/verify')
      .set('Authorization', `Bearer ${apiKeyToken}`);

    expect(res.statusCode).toEqual(200);
    expect(res.body.scopes).toEqual(['read']);
  });
});
