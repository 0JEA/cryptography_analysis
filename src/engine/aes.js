/*
AUMAT 395
John Andres | 1859353
Professor: Dr. Ha Tran

AES-128-CTR encrypt and decrypt using the browser's built-in Web Crypto API.
The key is derived by SHA-256 hashing the key string and taking the first 16 bytes.

CREDIT:
Thank you Dr. Ha Tran for the directed study and guidance in this class.
I also used Anthropic's Claude Sonnet 4.6 for consultation and help throughout this project.
Reference: MDN Web Docs — SubtleCrypto.encrypt(), SubtleCrypto.importKey(), SubtleCrypto.digest()
  https://developer.mozilla.org/en-US/docs/Web/API/SubtleCrypto
Reference: W3Schools (w3schools.com) — JavaScript async/await reference
*/
let cachedKey = null

export async function getAESKey(keyString) {
  if (cachedKey && cachedKey.keyString === keyString) return cachedKey.cryptoKey
  const keyBytes = new TextEncoder().encode(keyString)
  const hashBuffer = await crypto.subtle.digest('SHA-256', keyBytes)
  const first16 = hashBuffer.slice(0, 16)
  const cryptoKey = await crypto.subtle.importKey('raw', first16, { name: 'AES-CTR' }, false, ['encrypt', 'decrypt'])
  cachedKey = { keyString, cryptoKey }
  return cryptoKey
}

function makeCounter(blockId) {
  const counter = new Uint8Array(16)
  counter[0] = (blockId >>> 24) & 0xFF
  counter[1] = (blockId >>> 16) & 0xFF
  counter[2] = (blockId >>> 8)  & 0xFF
  counter[3] =  blockId         & 0xFF
  return counter
}

export async function aesEncryptBlock(key, data, blockId) {
  const encryptedBuffer = await crypto.subtle.encrypt({ name: 'AES-CTR', counter: makeCounter(blockId), length: 96 }, key, data)
  return new Uint8Array(encryptedBuffer)
}

export async function aesDecryptBlock(key, data, blockId) {
  const decryptedBuffer = await crypto.subtle.decrypt({ name: 'AES-CTR', counter: makeCounter(blockId), length: 96 }, key, data)
  return new Uint8Array(decryptedBuffer)
}
