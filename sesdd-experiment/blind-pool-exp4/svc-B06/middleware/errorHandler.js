const logger = require('pino')();

const errorHandler = (err, req, res, next) => {
  logger.error({
    error: err.message,
    stack: err.stack,
    request: {
      method: req.method,
      url: req.url,
      headers: req.headers,
      body: req.body
    }
  });

  res.status(500).json({ error: 'An unexpected error occurred' });
};

module.exports = errorHandler;
