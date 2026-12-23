const { Router } = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

const reportRoutes = (controller) =>
  Router().get('/api/admin/financial-report', asyncHandler(controller.financial));

module.exports = reportRoutes;
