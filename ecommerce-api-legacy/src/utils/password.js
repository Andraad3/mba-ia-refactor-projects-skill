const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);

const PREFIX = 'scrypt';
const SALT_BYTES = 16;
const KEY_BYTES = 64;

/** Gravado para quem se cadastra sem senha: nenhuma senha confere com ele. */
const UNUSABLE_PASSWORD = '!';

async function hashPassword(password) {
  const salt = crypto.randomBytes(SALT_BYTES);
  const key = await scrypt(password, salt, KEY_BYTES);
  return [PREFIX, salt.toString('hex'), key.toString('hex')].join('$');
}

async function verifyPassword(password, stored) {
  const [prefix, salt, key] = stored.split('$');
  if (!password || prefix !== PREFIX) return false;
  const candidate = await scrypt(password, Buffer.from(salt, 'hex'), KEY_BYTES);
  return crypto.timingSafeEqual(candidate, Buffer.from(key, 'hex'));
}

module.exports = { hashPassword, verifyPassword, UNUSABLE_PASSWORD };
