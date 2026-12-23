class UserModel {
  constructor(db) {
    this.db = db;
  }

  findByEmail(email, conn = this.db) {
    return conn.get('SELECT id, pass AS passwordHash FROM users WHERE email = ?', [email]);
  }

  async create({ name, email, passwordHash }, conn = this.db) {
    const { lastID } = await conn.run(
      'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
      [name, email, passwordHash],
    );
    return lastID;
  }

  async deleteById(id) {
    await this.db.run('DELETE FROM users WHERE id = ?', [id]);
  }
}

module.exports = UserModel;
