const { escape } = require('lodash');

module.exports.escapeHtml = (str) => {
  return escape(str);
};
