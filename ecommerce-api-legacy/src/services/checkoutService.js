const { PAYMENT_STATUS } = require('../models/paymentModel');
const { hashPassword, verifyPassword, UNUSABLE_PASSWORD } = require('../utils/password');
const {
  NotFoundError,
  PaymentDeniedError,
  UnauthorizedError,
  withFailureMessage,
} = require('../utils/errors');

class CheckoutService {
  constructor({ db, users, courses, enrollments, payments, auditLogs, gateway, logger }) {
    this.db = db;
    this.users = users;
    this.courses = courses;
    this.enrollments = enrollments;
    this.payments = payments;
    this.auditLogs = auditLogs;
    this.gateway = gateway;
    this.logger = logger;
  }

  async checkout({ name, email, password, courseId, card }) {
    const course = await this.courses.findActiveById(courseId);
    if (!course) throw new NotFoundError('Curso não encontrado');

    const isExistingUser = Boolean(await this.authenticate(email, password));

    const status = await this.gateway.authorize({ card, amount: course.price });
    if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeniedError('Pagamento recusado');

    const passwordHash = isExistingUser ? null : await this.hashForNewUser(password);

    const { userId, enrollmentId } = await this.db.transaction((tx) =>
      this.register({ name, email, password, passwordHash, course, status }, tx));

    this.logger.info(`Checkout concluído: curso=${course.id} usuário=${userId} matrícula=${enrollmentId}`);
    return { enrollmentId };
  }

  /** Devolve o id do usuário existente, ou null se o e-mail ainda não foi cadastrado. */
  async authenticate(email, password, conn) {
    const user = await this.users.findByEmail(email, conn);
    if (!user) return null;
    if (!(await verifyPassword(password, user.passwordHash))) {
      throw new UnauthorizedError('Credenciais inválidas');
    }
    return user.id;
  }

  hashForNewUser(password) {
    return password ? hashPassword(password) : UNUSABLE_PASSWORD;
  }

  async register({ name, email, password, passwordHash, course, status }, tx) {
    // Consulta de novo: outra requisição pode ter criado ou excluído o usuário.
    let userId = await this.authenticate(email, password, tx);
    if (userId === null) {
      const newUser = {
        name,
        email,
        passwordHash: passwordHash ?? (await this.hashForNewUser(password)),
      };
      userId = await withFailureMessage('Erro ao criar usuário', this.users.create(newUser, tx));
    }

    const enrollmentId = await withFailureMessage(
      'Erro Matrícula',
      this.enrollments.create({ userId, courseId: course.id }, tx),
    );
    await withFailureMessage(
      'Erro Pagamento',
      this.payments.create({ enrollmentId, amount: course.price, status }, tx),
    );
    await this.auditLogs.record(`Checkout curso ${course.id} por ${userId}`, tx);

    return { userId, enrollmentId };
  }
}

module.exports = CheckoutService;
