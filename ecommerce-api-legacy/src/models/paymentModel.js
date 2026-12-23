const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

class PaymentModel {
  constructor(db) {
    this.db = db;
  }

  async create({ enrollmentId, amount, status }, conn = this.db) {
    const { lastID } = await conn.run(
      'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
      [enrollmentId, amount, status],
    );
    return lastID;
  }
}

module.exports = { PaymentModel, PAYMENT_STATUS };
