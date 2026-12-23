const sqlite3 = require('sqlite3');

const IN_MEMORY = ':memory:';

/** Adapta o driver de callbacks para Promises, sem controle de concorrência. */
class Connection {
  constructor(driver) {
    this.driver = driver;
  }

  run(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.driver.run(sql, params, function onRun(err) {
        if (err) return reject(err);
        resolve({ lastID: this.lastID, changes: this.changes });
      });
    });
  }

  get(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.driver.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
  }

  all(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.driver.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });
  }
}

/**
 * O banco em memória só existe na conexão que o criou, então a aplicação
 * compartilha uma única conexão. Toda operação passa por uma fila, para que
 * nenhuma consulta de outra requisição entre no meio de uma transação.
 *
 * Dentro de `transaction`, use somente o `tx` recebido: chamar o próprio
 * Database ali esperaria pela fila que a transação está ocupando.
 */
class Database {
  constructor(connection, logger) {
    this.connection = connection;
    this.logger = logger;
    this.queue = Promise.resolve();
  }

  run(sql, params) {
    return this.enqueue(() => this.connection.run(sql, params));
  }

  get(sql, params) {
    return this.enqueue(() => this.connection.get(sql, params));
  }

  all(sql, params) {
    return this.enqueue(() => this.connection.all(sql, params));
  }

  transaction(work) {
    return this.enqueue(async () => {
      await this.connection.run('BEGIN');
      try {
        const result = await work(this.connection);
        await this.connection.run('COMMIT');
        return result;
      } catch (error) {
        await this.rollback();
        throw error;
      }
    });
  }

  async rollback() {
    try {
      await this.connection.run('ROLLBACK');
    } catch (error) {
      this.logger.error('Falha ao desfazer a transação', error);
    }
  }

  enqueue(operation) {
    const result = this.queue.then(operation);
    this.queue = result.catch(() => {});
    return result;
  }
}

function openDriver(filename) {
  return new Promise((resolve, reject) => {
    const driver = new sqlite3.Database(filename, (err) => (err ? reject(err) : resolve(driver)));
  });
}

async function createDatabase(logger) {
  const db = new Database(new Connection(await openDriver(IN_MEMORY)), logger);
  await db.run('PRAGMA foreign_keys = ON');
  return db;
}

module.exports = { createDatabase };
