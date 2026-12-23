const format = (level, message) => `${new Date().toISOString()} [${level}] ${message}\n`;

const logger = {
  info(message) {
    process.stdout.write(format('INFO', message));
  },
  error(message, cause) {
    process.stderr.write(format('ERROR', cause ? `${message}: ${cause.stack || cause}` : message));
  },
};

module.exports = logger;
