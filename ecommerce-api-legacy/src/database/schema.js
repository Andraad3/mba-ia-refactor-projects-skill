// enrollments.user_id vira NULL quando o usuário é excluído: o histórico
// financeiro é preservado e não passa para quem reutilizar o id.
const TABLES = [
  `CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name TEXT,
    email TEXT UNIQUE,
    pass TEXT
  )`,
  `CREATE TABLE courses (
    id INTEGER PRIMARY KEY,
    title TEXT,
    price REAL,
    active INTEGER
  )`,
  `CREATE TABLE enrollments (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    course_id INTEGER NOT NULL REFERENCES courses(id)
  )`,
  `CREATE TABLE payments (
    id INTEGER PRIMARY KEY,
    enrollment_id INTEGER NOT NULL UNIQUE REFERENCES enrollments(id),
    amount REAL,
    status TEXT
  )`,
  `CREATE TABLE audit_logs (
    id INTEGER PRIMARY KEY,
    action TEXT,
    created_at DATETIME
  )`,
];

async function createSchema(db) {
  for (const statement of TABLES) {
    await db.run(statement);
  }
}

module.exports = { createSchema };
