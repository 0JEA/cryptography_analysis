/*
AUMAT 395
John Andres | 1859353
Professor: Dr. Ha Tran

Image loading and canvas utilities.
Handles reading image files, drawing them to a canvas, and copying ImageData.

CREDIT:
Thank you Dr. Ha Tran for the directed study and guidance in this class.
I also used Anthropic's Claude Sonnet 4.6 for consultation and help throughout this project.
Reference: MDN Web Docs — Canvas API, ImageData, URL.createObjectURL(), FileReader
  https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API
Reference: W3Schools (w3schools.com) — HTML Canvas reference
*/
export function loadImage(file) {
  return new Promise((resolve, reject) => {
    if (!file.type.startsWith('image/')) return reject(new Error('Please upload an image'))
    const objectUrl = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => {
      URL.revokeObjectURL(objectUrl)
      const w = img.naturalWidth, h = img.naturalHeight
      const canvas = document.createElement('canvas')
      canvas.width = w; canvas.height = h
      const ctx = canvas.getContext('2d', { willReadFrequently: true })
      ctx.drawImage(img, 0, 0, w, h)
      resolve({ canvas, imageData: ctx.getImageData(0, 0, w, h), width: w, height: h })
    }
    img.onerror = () => { URL.revokeObjectURL(objectUrl); reject(new Error('Could not read image')) }
    img.src = objectUrl
  })
}

export function loadImageFromUrl(url) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => {
      const w = img.naturalWidth, h = img.naturalHeight
      const canvas = document.createElement('canvas')
      canvas.width = w; canvas.height = h
      const ctx = canvas.getContext('2d', { willReadFrequently: true })
      ctx.drawImage(img, 0, 0, w, h)
      resolve({ canvas, imageData: ctx.getImageData(0, 0, w, h), width: w, height: h })
    }
    img.onerror = () => reject(new Error('Could not load image'))
    img.src = url
  })
}

export function putImageData(canvas, imageData) {
  canvas.width = imageData.width; canvas.height = imageData.height
  canvas.getContext('2d', { willReadFrequently: true }).putImageData(imageData, 0, 0)
}

export function cloneImageData(source) {
  const copy = new ImageData(source.width, source.height)
  copy.data.set(source.data)
  return copy
}
