const request = require('supertest');
const app = require('../index');
const Subscription = require('../models/Subscription');

describe('Subscription API', () => {
  beforeAll(async () => {
    await Subscription.deleteMany({});
  });

  it('should create a new subscription', async () => {
    const res = await request(app)
      .post('/subscriptions')
      .send({
        url: 'https://example.com/webhook',
        event_types: ['user.created', 'user.updated'],
        secret: 'my-secret'
      });

    expect(res.statusCode).toEqual(201);
    expect(res.body).toHaveProperty('id');
    expect(res.body.url).toEqual('https://example.com/webhook');
    expect(res.body.event_types).toEqual(['user.created', 'user.updated']);
  });

  it('should delete a subscription', async () => {
    const subscription = new Subscription({
      url: 'https://example.com/webhook',
      eventTypes: ['user.created'],
      secret: 'my-secret',
      owner: 'test-owner'
    });
    await subscription.save();

    const res = await request(app)
      .delete(`/subscriptions/${subscription._id}`)
      .set('x-owner', 'test-owner');

    expect(res.statusCode).toEqual(204);
  });
});
