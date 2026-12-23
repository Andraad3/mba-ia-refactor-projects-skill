const express = require('express');

const { loadSettings } = require('./config/settings');
const { createDatabase } = require('./database/database');
const { createSchema } = require('./database/schema');
const { seedDatabase } = require('./database/seed');
const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const { PaymentModel } = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const SimulatedPaymentGateway = require('./services/paymentGateway');
const CheckoutService = require('./services/checkoutService');
const ReportService = require('./services/reportService');
const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');
const checkoutRoutes = require('./routes/checkoutRoutes');
const reportRoutes = require('./routes/reportRoutes');
const userRoutes = require('./routes/userRoutes');
const errorHandler = require('./middlewares/errorHandler');
const logger = require('./utils/logger');

async function main() {
  const settings = loadSettings();

  const db = await createDatabase(logger);
  const models = {
    users: new UserModel(db),
    courses: new CourseModel(db),
    enrollments: new EnrollmentModel(db),
    payments: new PaymentModel(db),
    auditLogs: new AuditLogModel(db),
  };
  await createSchema(db);
  await seedDatabase(db, models);

  const gateway = new SimulatedPaymentGateway();
  const checkoutService = new CheckoutService({ db, ...models, gateway, logger });
  const reportService = new ReportService(models);

  const app = express();
  app.use(express.json());
  app.use(checkoutRoutes(new CheckoutController(checkoutService)));
  app.use(reportRoutes(new ReportController(reportService)));
  app.use(userRoutes(new UserController(models.users)));
  app.use(errorHandler(logger));

  app.listen(settings.port, () => {
    logger.info(`Frankenstein LMS rodando na porta ${settings.port}...`);
  });
}

main().catch((error) => {
  logger.error('Falha ao iniciar a aplicação', error);
  process.exitCode = 1;
});
