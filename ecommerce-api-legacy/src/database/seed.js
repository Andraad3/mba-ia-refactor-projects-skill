const { hashPassword } = require('../utils/password');
const { PAYMENT_STATUS } = require('../models/paymentModel');

// Dados de desenvolvimento, recriados a cada boot.
const DEMO_USER = { name: 'Leonan', email: 'leonan@fullcycle.com.br', password: '123' };
const DEMO_COURSES = [
  { title: 'Clean Architecture', price: 997 },
  { title: 'Docker', price: 497 },
];

async function seedDatabase(db, { users, courses, enrollments, payments }) {
  const passwordHash = await hashPassword(DEMO_USER.password);

  await db.transaction(async (tx) => {
    const userId = await users.create({ ...DEMO_USER, passwordHash }, tx);
    const courseIds = [];
    for (const course of DEMO_COURSES) {
      courseIds.push(await courses.create(course, tx));
    }
    const enrollmentId = await enrollments.create({ userId, courseId: courseIds[0] }, tx);
    await payments.create(
      { enrollmentId, amount: DEMO_COURSES[0].price, status: PAYMENT_STATUS.PAID },
      tx,
    );
  });
}

module.exports = { seedDatabase };
