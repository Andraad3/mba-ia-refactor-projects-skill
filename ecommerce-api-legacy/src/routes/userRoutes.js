const { Router } = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

const userRoutes = (controller) =>
  Router().delete('/api/users/:id', asyncHandler(controller.remove));

module.exports = userRoutes;
