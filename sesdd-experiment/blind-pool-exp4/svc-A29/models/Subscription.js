const mongoose = require('mongoose');
const uniqueValidator = require('mongoose-unique-validator');

const subscriptionSchema = new mongoose.Schema({
  url: {
    type: String,
    required: true,
    validate: {
      validator: function(v) {
        return /^https?:\/\/.+\..+/.test(v);
      },
      message: props => `${props.value} is not a valid URL!`
    }
  },
  eventTypes: [{
    type: String,
    required: true
  }],
  secret: {
    type: String,
    required: true
  },
  owner: {
    type: String,
    required: true
  },
  createdAt: {
    type: Date,
    default: Date.now
  }
});

subscriptionSchema.plugin(uniqueValidator);

module.exports = mongoose.model('Subscription', subscriptionSchema);
