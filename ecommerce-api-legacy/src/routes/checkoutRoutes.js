const { Router } = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

const checkoutRoutes = (controller) =>
  Router().post('/api/checkout', asyncHandler(controller.create));

module.exports = checkoutRoutes;
