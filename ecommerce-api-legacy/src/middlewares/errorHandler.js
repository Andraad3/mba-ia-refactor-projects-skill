const { STATUS_CODES } = require('http');
const { AppError } = require('../utils/errors');

const INTERNAL_ERROR_MESSAGE = 'Erro DB';

const isClientError = (status) => status >= 400 && status < 500;

// O Express reconhece middleware de erro pelos 4 parâmetros.
const errorHandler = (logger) => (error, req, res, next) => {
  if (res.headersSent) return next(error);

  if (error instanceof AppError) {
    if (error.status >= 500) logger.error(error.message, error.cause);
    return res.status(error.status).send(error.message);
  }

  // Erros do próprio Express, como JSON malformado ou corpo grande demais.
  if (isClientError(error.status)) {
    return res.status(error.status).send(STATUS_CODES[error.status]);
  }

  logger.error(`Erro não tratado em ${req.method} ${req.path}`, error);
  return res.status(500).send(INTERNAL_ERROR_MESSAGE);
};

module.exports = errorHandler;
