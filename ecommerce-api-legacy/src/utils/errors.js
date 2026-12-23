class AppError extends Error {
  constructor(message, status, options) {
    super(message, options);
    this.name = this.constructor.name;
    this.status = status;
  }
}

class ValidationError extends AppError {
  constructor(message) {
    super(message, 400);
  }
}

class PaymentDeniedError extends AppError {
  constructor(message) {
    super(message, 400);
  }
}

class UnauthorizedError extends AppError {
  constructor(message) {
    super(message, 401);
  }
}

class NotFoundError extends AppError {
  constructor(message) {
    super(message, 404);
  }
}

class OperationError extends AppError {
  constructor(message, cause) {
    super(message, 500, { cause });
  }
}

/** Associa a falha de uma etapa à mensagem pública; a causa vai só para o log. */
async function withFailureMessage(message, operation) {
  try {
    return await operation;
  } catch (cause) {
    throw new OperationError(message, cause);
  }
}

module.exports = {
  AppError,
  ValidationError,
  PaymentDeniedError,
  UnauthorizedError,
  NotFoundError,
  withFailureMessage,
};
