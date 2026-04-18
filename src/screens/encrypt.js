/*
AUMAT 395
John Andres | 1859353
Professor: Dr. Ha Tran

Encryption screen. Drives the side-by-side RC4 stream cipher and AES-128-CTR
block cipher animation, handles encrypt/decrypt/pause/reset controls, and
manages the block grid overlay and stats display.

CREDIT:
Thank you Dr. Ha Tran for the directed study and guidance in this class.
I also used Anthropic's Claude Sonnet 4.6 for consultation and help throughout this project.
Reference: MDN Web Docs — requestAnimationFrame, Canvas API, Web Crypto API, Blob, URL.createObjectURL()
  https://developer.mozilla.org/en-US/docs/Web/API/window/requestAnimationFrame
Reference: W3Schools (w3schools.com) — JavaScript DOM events and async/await reference
*/
import { seekRC4, processBatch } from '../engine/prng.js'
import { getAESKey, aesEncryptBlock, aesDecryptBlock } from '../engine/aes.js'
import { cloneImageData, putImageData } from '../engine/imageUtils.js'
import { DEMO_KEY } from '../constants.js'
import { appState } from '../app.js'

const streamCanvas      = document.getElementById('stream-canvas')
const blockCanvas       = document.getElementById('block-canvas')
const blockGridOverlay  = document.getElementById('block-grid-overlay')
const blockFlashOverlay = document.getElementById('block-flash-overlay')
const progressFill      = document.getElementById('progress-fill')
const progressLabel     = document.getElementById('progress-label')
const completeBanner    = document.getElementById('complete-banner')
const streamStartMarker = document.getElementById('stream-start-marker')
const blockStartMarker  = document.getElementById('block-start-marker')
const streamKeyEl       = document.getElementById('stream-key')
const streamByteEl      = document.getElementById('stream-byte')
const streamEncKbEl     = document.getElementById('stream-enc-kb')
const blockKeyEl        = document.getElementById('block-key')
const blockEncKbEl      = document.getElementById('block-enc-kb')
const speedSlider       = document.getElementById('speed-slider')
const speedValueEl      = document.getElementById('speed-value')
const btnStart          = document.getElementById('btn-start')
const btnPause          = document.getElementById('btn-pause')
const btnDecrypt        = document.getElementById('btn-decrypt')
const btnReset          = document.getElementById('btn-reset')
const btnSaveStream     = document.getElementById('btn-save-stream')
const btnSaveBlock      = document.getElementById('btn-save-block')
const btnSaveBoth       = document.getElementById('btn-save-both')
const statusBadge       = document.getElementById('status-badge')

let originalImageData = null
let workingImageData  = null
let prngState         = null
let currentIndex      = 0
let startIndex        = 0
let totalPixels       = 0
let encryptMode       = 'encrypt'
let appStatus         = 'idle'
let lastCompletedOp   = null
let pixelsPerFrame    = 50
let rafHandle         = null
let statsIntervalId   = null

const BLOCK_SIZE = 16
let aesKey          = null
let processedBlocks = new Set()
let originalBlocks  = new Map()
let encryptedBlocks = new Map()
let decryptedBlocks = new Map()
let canvasWidth     = 0
let canvasHeight    = 0

function updateButtons() {
  const isReady      = appStatus === 'ready'
  const isEncrypting = appStatus === 'encrypting'
  const isDecrypting = appStatus === 'decrypting'
  const isPaused     = appStatus === 'paused'
  const isDone       = appStatus === 'done'
  const isRunning    = isEncrypting || isDecrypting

  btnStart.disabled   = !isReady
  btnPause.disabled   = !(isRunning || isPaused)
  btnDecrypt.disabled = !(isDone || isReady)
  btnReset.disabled   = !(isPaused || isDone)
  btnPause.textContent = isPaused ? '▶ RESUME' : '⏸ PAUSE'
}

function updateStatusBadge() {
  if (!statusBadge) return
  statusBadge.textContent = appStatus.toUpperCase()
  statusBadge.className = `status-badge ${appStatus}`
}

function updateStats() {
  const encryptablePixels = totalPixels - startIndex
  const pct = encryptablePixels > 0 ? Math.min(100, Math.round((currentIndex - startIndex) / encryptablePixels * 100)) : 0

  progressFill.style.width  = `${pct}%`
  progressLabel.textContent = `${pct}%`
  streamByteEl.textContent = (currentIndex * 3).toLocaleString()

  const pixelsProcessed = Math.max(0, currentIndex - startIndex)
  const pixelsRemaining = Math.max(0, totalPixels - currentIndex)
  const isDecryptDone   = appStatus === 'ready' && lastCompletedOp === 'decrypt'

  const streamKB = isDecryptDone ? '0.0' : encryptMode === 'decrypt' ? Math.max(0, pixelsRemaining * 3 / 1024).toFixed(1) : (pixelsProcessed * 3 / 1024).toFixed(1)
  const aesKB = isDecryptDone ? '0.0' : encryptMode === 'decrypt' ? (Math.ceil(pixelsRemaining / 256) * 768 / 1024).toFixed(1) : (Math.floor(pixelsProcessed / 256) * 768 / 1024).toFixed(1)

  streamEncKbEl.textContent = `${streamKB} KB`
  blockEncKbEl.textContent  = `${aesKB} KB`
}

function updateStartMarkers() {
  const imageData = appState.imageData
  if (!imageData) return
  const xPct = (startIndex % imageData.width) / imageData.width * 100
  const yPct = Math.floor(startIndex / imageData.width) / imageData.height * 100
  for (const marker of [streamStartMarker, blockStartMarker]) {
    marker.style.left = `${xPct}%`
    marker.style.top  = `${yPct}%`
    marker.classList.remove('hidden')
  }
}

function showCompleteBanner(text, isDecrypt) {
  completeBanner.textContent = text
  completeBanner.className   = `complete-banner${isDecrypt ? ' decrypt-banner' : ''}`
  completeBanner.classList.remove('hidden')
}

function hideCompleteBanner() {
  completeBanner.classList.add('hidden')
}

function extractOriginalBlocks(imageData) {
  const w = imageData.width
  const h = imageData.height
  const blocksX = Math.ceil(w / BLOCK_SIZE)
  const blocksY = Math.ceil(h / BLOCK_SIZE)
  const blockMap = new Map()

  for (let blockId = 0; blockId < blocksX * blocksY; blockId++) {
    const blockRow = Math.floor(blockId / blocksX)
    const blockCol = blockId % blocksX
    const srcX = blockCol * BLOCK_SIZE
    const srcY = blockRow * BLOCK_SIZE
    const bw = Math.min(BLOCK_SIZE, w - srcX)
    const bh = Math.min(BLOCK_SIZE, h - srcY)
    const pixels = new Uint8Array(bw * bh * 4)
    for (let row = 0; row < bh; row++) {
      for (let col = 0; col < bw; col++) {
        const srcPixel = ((srcY + row) * w + (srcX + col)) * 4
        const dstPixel = (row * bw + col) * 4
        pixels[dstPixel] = imageData.data[srcPixel]
        pixels[dstPixel + 1] = imageData.data[srcPixel + 1]
        pixels[dstPixel + 2] = imageData.data[srcPixel + 2]
        pixels[dstPixel + 3] = imageData.data[srcPixel + 3]
      }
    }
    blockMap.set(blockId, { pixels, bw, bh, srcX, srcY })
  }
  return blockMap
}

function drawBlockOnCanvas(ctx, pixels, bw, bh, srcX, srcY) {
  const imgData = ctx.createImageData(bw, bh)
  for (let i = 0; i < pixels.length; i++) imgData.data[i] = pixels[i]
  for (let i = 3; i < imgData.data.length; i += 4) imgData.data[i] = 255
  ctx.putImageData(imgData, srcX, srcY)
}

function addBlockFlash(blockRow, blockCol) {
  const div = document.createElement('div')
  div.className = 'block-flash'
  div.style.left = `${(blockCol * BLOCK_SIZE / canvasWidth) * 100}%`
  div.style.top = `${(blockRow * BLOCK_SIZE / canvasHeight) * 100}%`
  div.style.width = `${(BLOCK_SIZE / canvasWidth) * 100}%`
  div.style.height = `${(BLOCK_SIZE / canvasHeight) * 100}%`
  blockFlashOverlay.appendChild(div)
  setTimeout(() => div.remove(), 500)
}

function updateBlockGrid(w, h) {
  blockGridOverlay.style.setProperty('--block-w', `${(BLOCK_SIZE / w) * 100}%`)
  blockGridOverlay.style.setProperty('--block-h', `${(BLOCK_SIZE / h) * 100}%`)
}

function syncBlockCanvas(pixelIndex) {
  const ctx = blockCanvas.getContext('2d', { willReadFrequently: true })
  if (canvasWidth === 0 || !aesKey) return
  const blocksX = Math.ceil(canvasWidth / BLOCK_SIZE)
  const blocksY = Math.ceil(canvasHeight / BLOCK_SIZE)

  for (let blockId = 0; blockId < blocksX * blocksY; blockId++) {
    if (processedBlocks.has(blockId)) continue
    const blockRow = Math.floor(blockId / blocksX)
    const blockCol = blockId % blocksX
    const lastRow = Math.min((blockRow + 1) * BLOCK_SIZE - 1, canvasHeight - 1)
    const lastCol = Math.min((blockCol + 1) * BLOCK_SIZE - 1, canvasWidth - 1)
    if (pixelIndex <= lastRow * canvasWidth + lastCol) continue

    processedBlocks.add(blockId)
    const blockInfo = originalBlocks.get(blockId)
    if (!blockInfo) continue

    const { pixels: origPixels, bw, bh, srcX, srcY } = blockInfo
    if (encryptMode === 'encrypt') {
      aesEncryptBlock(aesKey, origPixels, blockId).then(encryptedPixels => {
        encryptedBlocks.set(blockId, encryptedPixels)
        drawBlockOnCanvas(ctx, encryptedPixels, bw, bh, srcX, srcY)
        addBlockFlash(blockRow, blockCol)
      })
    } else {
      const decryptedPixels = decryptedBlocks.get(blockId) ?? origPixels
      drawBlockOnCanvas(ctx, decryptedPixels, bw, bh, srcX, srcY)
      addBlockFlash(blockRow, blockCol)
    }
  }
}

function resetBlockCanvas(imageData, mode, startIdx) {
  processedBlocks.clear()
  blockFlashOverlay.innerHTML = ''
  canvasWidth = imageData.width
  canvasHeight = imageData.height
  blockCanvas.width = canvasWidth
  blockCanvas.height = canvasHeight
  updateBlockGrid(canvasWidth, canvasHeight)

  const ctx = blockCanvas.getContext('2d', { willReadFrequently: true })
  const blocksX = Math.ceil(canvasWidth / BLOCK_SIZE)
  const blocksY = Math.ceil(canvasHeight / BLOCK_SIZE)

  if (mode === 'encrypt') {
    ctx.putImageData(imageData, 0, 0)
    originalBlocks = extractOriginalBlocks(imageData)
    encryptedBlocks = new Map()
    decryptedBlocks = new Map()
    for (let blockId = 0; blockId < blocksX * blocksY; blockId++) {
      const lastRow = Math.min((Math.floor(blockId / blocksX) + 1) * BLOCK_SIZE - 1, canvasHeight - 1)
      const lastCol = Math.min((blockId % blocksX + 1) * BLOCK_SIZE - 1, canvasWidth - 1)
      if (lastRow * canvasWidth + lastCol < startIdx) processedBlocks.add(blockId)
    }
  } else {
    ctx.putImageData(imageData, 0, 0)
    for (let blockId = 0; blockId < blocksX * blocksY; blockId++) {
      const lastRow = Math.min((Math.floor(blockId / blocksX) + 1) * BLOCK_SIZE - 1, canvasHeight - 1)
      const lastCol = Math.min((blockId % blocksX + 1) * BLOCK_SIZE - 1, canvasWidth - 1)
      if (lastRow * canvasWidth + lastCol < startIdx) {
        processedBlocks.add(blockId)
        continue
      }
      const encPixels = encryptedBlocks.get(blockId)
      if (encPixels) {
        const { bw, bh, srcX, srcY } = originalBlocks.get(blockId)
        drawBlockOnCanvas(ctx, encPixels, bw, bh, srcX, srcY)
      }
    }
  }
}

async function prepareUploadDecrypt() {
  if (encryptedBlocks.size > 0 || !aesKey) return
  const decryptPromises = []
  for (const [blockId, blockInfo] of originalBlocks) {
    decryptPromises.push(aesDecryptBlock(aesKey, blockInfo.pixels, blockId).then(decPixels => {
      decryptedBlocks.set(blockId, decPixels)
    }))
  }
  await Promise.all(decryptPromises)
}

function animationFrame() {
  if (!workingImageData || !prngState) return
  const processed = processBatch(workingImageData, prngState, currentIndex, pixelsPerFrame, totalPixels)
  currentIndex += processed
  streamCanvas.getContext('2d', { willReadFrequently: true }).putImageData(workingImageData, 0, 0)
  syncBlockCanvas(currentIndex)
  if (currentIndex >= totalPixels) {
    stopAnimation()
    if (encryptMode === 'decrypt') onDecryptDone()
    else onEncryptDone()
    return
  }
  rafHandle = requestAnimationFrame(animationFrame)
}

function startAnimation() {
  if (!rafHandle) rafHandle = requestAnimationFrame(animationFrame)
}

function stopAnimation() {
  if (rafHandle) { cancelAnimationFrame(rafHandle); rafHandle = null }
}

function initSession() {
  stopAnimation()
  clearInterval(statsIntervalId)
  const imageData = appState.imageData
  const start = appState.startIndex
  totalPixels = imageData.width * imageData.height
  startIndex = start
  currentIndex = start
  encryptMode = 'encrypt'
  appStatus = 'ready'
  lastCompletedOp = null
  originalImageData = cloneImageData(imageData)
  workingImageData = cloneImageData(imageData)
  prngState = seekRC4(DEMO_KEY, startIndex * 3)
  streamCanvas.width = imageData.width
  streamCanvas.height = imageData.height
  putImageData(streamCanvas, workingImageData)
  canvasWidth = imageData.width
  canvasHeight = imageData.height
  resetBlockCanvas(imageData, 'encrypt', startIndex)
  updateStartMarkers()
  streamKeyEl.textContent = DEMO_KEY
  blockKeyEl.textContent = DEMO_KEY
  updateStats()
  updateStatusBadge()
  updateButtons()
  hideCompleteBanner()
}

function onEncryptDone() {
  clearInterval(statsIntervalId)
  lastCompletedOp = 'encrypt'; appStatus = 'done'
  updateStatusBadge(); updateButtons(); updateStats()
  showCompleteBanner('✓ Encryption Complete', false)
}

function onDecryptDone() {
  clearInterval(statsIntervalId)
  lastCompletedOp = 'decrypt'; appStatus = 'ready'
  updateStatusBadge(); updateButtons(); updateStats()
  showCompleteBanner('↩ Decryption Complete — Ready to Encrypt Again', true)
}

function handleStart() {
  hideCompleteBanner(); lastCompletedOp = null; appStatus = 'encrypting'
  updateStatusBadge(); updateButtons(); startAnimation()
  statsIntervalId = setInterval(updateStats, 200)
}

function handlePause() {
  stopAnimation(); clearInterval(statsIntervalId); appStatus = 'paused'
  updateStatusBadge(); updateButtons()
}

function handleResume() {
  appStatus = encryptMode === 'decrypt' ? 'decrypting' : 'encrypting'
  updateStatusBadge(); updateButtons(); startAnimation()
  statsIntervalId = setInterval(updateStats, 200)
}

async function handleDecrypt() {
  hideCompleteBanner(); lastCompletedOp = null; stopAnimation(); clearInterval(statsIntervalId)
  if (appStatus === 'ready') await prepareUploadDecrypt()
  encryptMode = 'decrypt'; currentIndex = startIndex; appStatus = 'decrypting'
  const decryptStartImage = cloneImageData(encryptedBlocks.size > 0 ? workingImageData : originalImageData)
  if (encryptedBlocks.size === 0) {
    const encryptState = seekRC4(DEMO_KEY, startIndex * 3)
    processBatch(decryptStartImage, encryptState, startIndex, totalPixels - startIndex, totalPixels)
  }
  workingImageData = decryptStartImage
  prngState = seekRC4(DEMO_KEY, startIndex * 3)
  putImageData(streamCanvas, workingImageData)
  resetBlockCanvas(originalImageData, 'decrypt', startIndex)
  updateStatusBadge(); updateButtons(); startAnimation()
  statsIntervalId = setInterval(updateStats, 200)
}

function handleReset() {
  stopAnimation(); clearInterval(statsIntervalId); lastCompletedOp = null
  hideCompleteBanner(); initSession()
}

function handleSpeedChange() {
  pixelsPerFrame = Number(speedSlider.value)
  speedValueEl.textContent = pixelsPerFrame >= 4000 ? 'FAST' : pixelsPerFrame >= 1000 ? 'MED' : 'SLOW'
}

function saveCanvas(canvas, filename) {
  if (!canvas) return
  canvas.toBlob(blob => {
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url; link.download = filename
    document.body.appendChild(link); link.click(); document.body.removeChild(link)
    setTimeout(() => URL.revokeObjectURL(url), 5000)
  }, 'image/png')
}

export function initEncryptScreen() {
  getAESKey(DEMO_KEY).then(key => { aesKey = key })
  btnStart.addEventListener('click', handleStart)
  btnPause.addEventListener('click', () => {
    if (appStatus === 'encrypting' || appStatus === 'decrypting') handlePause()
    else if (appStatus === 'paused') handleResume()
  })
  btnDecrypt.addEventListener('click', handleDecrypt)
  btnReset.addEventListener('click', handleReset)
  btnSaveStream.addEventListener('click', () => saveCanvas(streamCanvas, 'rc4-stream.png'))
  btnSaveBlock.addEventListener('click', () => saveCanvas(blockCanvas, 'aes-block.png'))
  btnSaveBoth.addEventListener('click', () => {
    saveCanvas(streamCanvas, 'rc4-stream.png')
    saveCanvas(blockCanvas, 'aes-block.png')
  })
  speedSlider.addEventListener('input', handleSpeedChange)
  document.getElementById('screen-encrypt').addEventListener('show', initSession)
}
