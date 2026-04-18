/*
AUMAT 395
John Andres | 1859353
Professor: Dr. Ha Tran

Entry point. Manages screen state and bootstraps the upload and encrypt screens.

CREDIT:
Thank you Dr. Ha Tran for the directed study and guidance in this class.
I also used Anthropic's Claude Sonnet 4.6 for consultation and help throughout this project.
Reference: MDN Web Docs (developer.mozilla.org) — CustomEvent, classList, querySelectorAll
Reference: W3Schools (w3schools.com) — general JavaScript and DOM reference
*/
import { initUploadScreen } from './screens/upload.js'
import { initEncryptScreen } from './screens/encrypt.js'

export const appState = {
  imageData: null,
  startIndex: 0,
}

const screenElements = {
  upload: document.getElementById('screen-upload'),
  encrypt: document.getElementById('screen-encrypt'),
}

export function showScreen(name) {
  for (const [key, element] of Object.entries(screenElements)) {
    element.classList.toggle('hidden', key !== name)
  }
  screenElements[name].dispatchEvent(new CustomEvent('show'))
}

initUploadScreen()
initEncryptScreen()
showScreen('upload')
