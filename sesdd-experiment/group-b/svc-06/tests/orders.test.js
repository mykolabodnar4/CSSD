const chai = require('chai@5.1.2');
const supertest = require('supertest@7.0.0');
const app = require('../server');
const expect = chai.expect;

describe('Orders API', () => {
  let token;
  let orderId;

  before(async () => {
    // Mock login to get a token (this is a placeholder; actual auth setup needed)
    token = 'mock_jwt_token';
  });

  describe('POST /orders', () => {
    it('should create a new order', async () => {
      const res = await supertest(app)
        .post('/orders')
        .set('Cookie', `auth_token=${token}`)
        .send({
          items: [{ productId: 'prod1', quantity: 2 }]
        });

      expect(res.status).to.equal(201);
      expect(res.body).to.have.property('id');
      orderId = res.body.id;
    });

    it('should reject invalid input', async () => {
      const res = await supertest(app)
        .post('/orders')
        .set('Cookie', `auth_token=${token}`)
        .send({
          items: []
        });

      expect(res.status).to.equal(400);
      expect(res.body.error).to.equal('Invalid input');
    });
  });

  describe('GET /orders', () => {
    it('should return user orders', async () => {
      const res = await supertest(app)
        .get('/orders')
        .set('Cookie', `auth_token=${token}`);

      expect(res.status).to.equal(200);
      expect(res.body).to.be.an('array');
    });
  });

  describe('GET /orders/:id', () => {
    it('should return specific order if owner', async () => {
      const res = await supertest(app)
        .get(`/orders/${orderId}`)
        .set('Cookie', `auth_token=${token}`);

      expect(res.status).to.equal(200);
      expect(res.body).to.have.property('_id', orderId);
    });
  });
});
