/*
AUMAT 395
John Andres | 1859353
Professor: Dr. Ha Tran

RC4 Drop-256 stream cipher implementation in plain JavaScript.
Used as the PRNG to XOR against image pixel data for the stream cipher demo.

CREDIT:
Thank you Dr. Ha Tran for the directed study and guidance in this class.
I also used Anthropic's Claude Sonnet 4.6 for consultation and help throughout this project.
Reference: MDN Web Docs — Uint8Array, TypedArrays
  https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Uint8Array
Reference: W3Schools (w3schools.com) — JavaScript bitwise operators reference
*/
export function initRC4(key) {
  const permutation = new Uint8Array(256)
  for (let k = 0; k < 256; k++) permutation[k] = k

  const keyBytes = Array.from(key).map(char => char.charCodeAt(0))
  let swapIndex = 0
  for (let k = 0; k < 256; k++) {
    swapIndex = (swapIndex + permutation[k] + keyBytes[k % keyBytes.length]) & 0xff
    const temp = permutation[k]
    permutation[k] = permutation[swapIndex]
    permutation[swapIndex] = temp
  }

  const state = { permutation, indexI: 0, indexJ: 0 }
  for (let k = 0; k < 256; k++) nextByte(state)
  return state
}

export function nextByte(state) {
  state.indexI = (state.indexI + 1) & 0xff
  state.indexJ = (state.indexJ + state.permutation[state.indexI]) & 0xff
  const temp = state.permutation[state.indexI]
  state.permutation[state.indexI] = state.permutation[state.indexJ]
  state.permutation[state.indexJ] = temp
  return state.permutation[(state.permutation[state.indexI] + state.permutation[state.indexJ]) & 0xff]
}

export function seekRC4(key, byteOffset) {
  const state = initRC4(key)
  for (let k = 0; k < byteOffset; k++) nextByte(state)
  return state
}

export function processBatch(imageData, prngState, startPixel, batchSize, totalPixels) {
  const pixelData = imageData.data
  const endPixel = Math.min(startPixel + batchSize, totalPixels)
  for (let i = startPixel; i < endPixel; i++) {
    const off = i * 4
    pixelData[off] ^= nextByte(prngState)
    pixelData[off + 1] ^= nextByte(prngState)
    pixelData[off + 2] ^= nextByte(prngState)
  }
  return endPixel - startPixel
}
