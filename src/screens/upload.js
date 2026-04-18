/*
AUMAT 395
John Andres | 1859353
Professor: Dr. Ha Tran

Upload screen. Handles file input, drag-and-drop, camera capture, and
loading sample images by URL before handing off to the encrypt screen.

CREDIT:
Thank you Dr. Ha Tran for the directed study and guidance in this class.
I also used Anthropic's Claude Sonnet 4.6 for consultation and help throughout this project.
Reference: MDN Web Docs — File API, Drag and Drop API, DataTransfer
  https://developer.mozilla.org/en-US/docs/Web/API/File_API
Reference: W3Schools (w3schools.com) — HTML drag and drop and file input reference
*/
import { loadImage, loadImageFromUrl } from '../engine/imageUtils.js'
import { appState, showScreen } from '../app.js'

export function initUploadScreen() {
  const inputCamera   = document.getElementById('input-camera')
  const inputFile     = document.getElementById('input-file')
  const btnCamera     = document.getElementById('btn-camera')
  const btnFile       = document.getElementById('btn-file')
  const uploadLoading = document.getElementById('upload-loading')
  const uploadContent = document.getElementById('upload-content')
  const errorText     = document.getElementById('upload-error-text')
  const errorEl       = document.getElementById('upload-error')
  const dropzone      = document.getElementById('dropzone')

  function setLoading(isLoading) {
    uploadLoading.classList.toggle('hidden', !isLoading)
    uploadContent.classList.toggle('hidden', isLoading)
  }

  async function handleFile(file) {
    if (!file) return
    errorEl.classList.add('hidden')
    setLoading(true)
    try {
      const result = await loadImage(file)
      appState.imageData = result.imageData
      appState.startIndex = 0
      showScreen('encrypt')
    } catch (err) {
      errorText.textContent = err.message
      errorEl.classList.remove('hidden')
    } finally {
      setLoading(false)
    }
  }

  async function handleSample(url) {
    errorEl.classList.add('hidden')
    setLoading(true)
    try {
      const result = await loadImageFromUrl(url)
      appState.imageData = result.imageData
      appState.startIndex = 0
      showScreen('encrypt')
    } catch (err) {
      errorText.textContent = err.message
      errorEl.classList.remove('hidden')
    } finally {
      setLoading(false)
    }
  }

  btnCamera.addEventListener('click', () => inputCamera.click())
  btnFile.addEventListener('click', () => inputFile.click())
  inputCamera.addEventListener('change', e => { handleFile(e.target.files?.[0]); e.target.value = '' })
  inputFile.addEventListener('change', e => { handleFile(e.target.files?.[0]); e.target.value = '' })

  dropzone.addEventListener('dragover', e => { e.preventDefault(); dropzone.classList.add('dragging') })
  dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragging'))
  dropzone.addEventListener('drop', e => { e.preventDefault(); dropzone.classList.remove('dragging'); handleFile(e.dataTransfer.files?.[0]) })

  document.querySelectorAll('.sample-btn').forEach(btn => {
    btn.addEventListener('click', () => handleSample(btn.dataset.url))
  })
}
