const request = require('supertest');
const app = require('../index');
const Subscription = require('../models/Subscription');

describe('Subscriptions API', () => {
  beforeAll(async () => {
    // Clear the database before tests
    await Subscription.deleteMany({});
  });

  it('should create a new subscription', async () => {
    const response = await request(app)
      .post('/subscriptions')
      .send({
        url: 'https://example.com/webhook',
        event_types: ['user.created', 'user.updated'],
        secret: 'my-secret'
      });

    expect(response.statusCode).toBe(201);
    expect(response.body).toHaveProperty('_id');
    expect(response.body.url).toBe('https://example.com/webhook');
  });

  it('should delete a subscription', async () => {
    const subscription = new Subscription({
      url: 'https://example.com/webhook',
      eventTypes: ['user.created'],
      secret: 'my-secret',
      owner: 'test-owner'
    });
    await subscription.save();

    const response = await request(app)
      .delete(`/subscriptions/${subscription._id}`);

    expect(response.statusCode).toBe(204);

    const deleted = await Subscription.findById(subscription._id);
    expect(deleted).toBeNull();
  });
});
