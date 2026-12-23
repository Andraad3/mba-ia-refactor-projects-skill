class AuditLogModel {
  constructor(db) {
    this.db = db;
  }

  async record(action, conn = this.db) {
    await conn.run(
      "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))",
      [action],
    );
  }
}

module.exports = AuditLogModel;
