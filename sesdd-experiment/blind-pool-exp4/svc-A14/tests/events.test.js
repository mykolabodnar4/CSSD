const request = require('supertest');
const app = require('../index');
const Subscription = require('../models/Subscription');
const DeliveryAttempt = require('../models/DeliveryAttempt');

describe('Events API', () => {
  beforeAll(async () => {
    await Subscription.deleteMany({});
    await DeliveryAttempt.deleteMany({});
  });

  it('should enqueue an event for delivery', async () => {
    const subscription = new Subscription({
      url: 'https://example.com/webhook',
      eventTypes: ['user.created'],
      secret: 'my-secret',
      owner: 'test-owner'
    });
    await subscription.save();

    const response = await request(app)
      .post('/events')
      .send({
        event_type: 'user.created',
        payload: { id: 1, name: 'Test User' }
      });

    expect(response.statusCode).toBe(202);
    expect(response.body.deliveryCount).toBe(1);

    const attempts = await DeliveryAttempt.find({});
    expect(attempts.length).toBe(1);
  });
});
