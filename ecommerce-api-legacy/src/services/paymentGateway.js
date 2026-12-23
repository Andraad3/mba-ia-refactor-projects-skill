const { PAYMENT_STATUS } = require('../models/paymentModel');

const APPROVED_CARD_PREFIX = '4';

/** Gateway simulado: aprova cartões iniciados por 4. Nunca registre o cartão em log. */
class SimulatedPaymentGateway {
  async authorize({ card }) {
    return card.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
  }
}

module.exports = SimulatedPaymentGateway;
