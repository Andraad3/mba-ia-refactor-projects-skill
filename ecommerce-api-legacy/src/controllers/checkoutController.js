const { ValidationError } = require('../utils/errors');

const isText = (value) => typeof value === 'string';
const isMissing = (value) => value === undefined || value === null;

/** Traduz os campos do contrato público para os nomes internos. */
function parseCheckout(body) {
  const { usr: name, eml: email, pwd: password, c_id: courseId, card } = body;

  const hasRequiredFields = name && email && courseId && card;
  const hasValidTypes = isText(card) && (isMissing(password) || isText(password));
  if (!hasRequiredFields || !hasValidTypes) throw new ValidationError('Bad Request');

  return { name, email, password, courseId, card };
}

class CheckoutController {
  constructor(checkoutService) {
    this.checkoutService = checkoutService;
  }

  create = async (req, res) => {
    const { enrollmentId } = await this.checkoutService.checkout(parseCheckout(req.body));
    res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
  };
}

module.exports = CheckoutController;
