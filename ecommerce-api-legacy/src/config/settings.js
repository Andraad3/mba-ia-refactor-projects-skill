const DEFAULT_PORT = 3000;
const MAX_PORT = 65535;

function parsePort(value) {
  if (value === undefined || value === '') return DEFAULT_PORT;
  const port = Number(value);
  if (!Number.isInteger(port) || port < 0 || port > MAX_PORT) {
    throw new Error(`PORT inválida: ${value}`);
  }
  return port;
}

function loadSettings(env = process.env) {
  return { port: parsePort(env.PORT) };
}

module.exports = { loadSettings };
