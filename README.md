# SAC Cipher Demo

**John Andres | 1859353**
AUMAT 395 — Directed Study
Professor: Dr. Ha Tran

---

## Thank You

Thank you to Dr. Ha Tran for the directed study and all the guidance throughout this class.

Thank you to Rosanna Heise for sharing knowledge on low-level primitive types such as uint8.

**I also used Anthropic's Claude Sonnet 4.6 for consultation and clarification throughout this project.**

---

## Libraries and Tools Used

### Python (analysis scripts)
- [NumPy](https://numpy.org) — array math and pixel manipulation
- [Matplotlib](https://matplotlib.org) — all plots and figures
- [Pillow](https://python-pillow.org) — reading and writing image files
- [SciPy](https://scipy.org) — chi-squared test and Pearson correlation
- [scikit-image](https://scikit-image.org) — Shannon entropy, MSE, and PSNR metrics
- [arc4](https://pypi.org/project/arc4) — RC4 cipher implemented in C
- [cryptography](https://cryptography.io) — AES-128-CTR via OpenSSL

### Web (cipher demo)
- [Google Fonts](https://fonts.google.com) — Orbitron and Share Tech Mono typefaces
- Web Crypto API (built into the browser) — AES-CTR encryption and SHA-256 key derivation
- Canvas API (built into the browser) — image rendering and pixel manipulation
- File API (built into the browser) — file input and drag-and-drop upload

---

## References

### Cryptography concepts
- RC4 stream cipher — https://en.wikipedia.org/wiki/RC4
- RC4 Drop-256 (why we discard the first 256 bytes) — https://en.wikipedia.org/wiki/RC4#Fluhrer,_Mantin_and_Shamir_attack
- AES-CTR block cipher mode — https://en.wikipedia.org/wiki/Block_cipher_mode_of_operation#Counter_(CTR)

### Analysis metrics
- Shannon entropy — https://en.wikipedia.org/wiki/Entropy_(information_theory)
- Chi-squared test — https://en.wikipedia.org/wiki/Chi-squared_test
- Pearson correlation coefficient — https://en.wikipedia.org/wiki/Pearson_correlation_coefficient
- MSE and PSNR — https://en.wikipedia.org/wiki/Peak_signal-to-noise_ratio

### Library documentation
- scikit-image metrics — https://scikit-image.org/docs/stable/api/skimage.metrics.html
- SciPy stats — https://docs.scipy.org/doc/scipy/reference/stats.html
- cryptography library (AES) — https://cryptography.io/en/latest/hazmat/primitives/symmetric-encryption/
- Matplotlib API — https://matplotlib.org/stable/api/index.html
- Python time.perf_counter — https://docs.python.org/3/library/time.html#time.perf_counter
- MDN Web Docs — SubtleCrypto (Web Crypto API) — https://developer.mozilla.org/en-US/docs/Web/API/SubtleCrypto
- MDN Web Docs — Canvas API — https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API
- MDN Web Docs — File API — https://developer.mozilla.org/en-US/docs/Web/API/File_API
- MDN Web Docs — requestAnimationFrame — https://developer.mozilla.org/en-US/docs/Web/API/window/requestAnimationFrame
- W3Schools — general JavaScript, DOM, drag-and-drop, and canvas reference — https://www.w3schools.com

---

## Running the Website

The site uses JavaScript ES modules, which means it **cannot** be opened by double-clicking `index.html` — browsers will block the imports. You need a local server.

The simplest way if you have Python installed:

```bash
python -m http.server 8000
```

Then open your browser and go to `http://localhost:8000`.

---

## Running the Analysis Scripts

First, set up the Python environment (only needs to be done once):

```bash
python -m venv analysis/.venv
source analysis/.venv/bin/activate
pip install -r analysis/requirements.txt
```

On future runs, just activate the environment first:

```bash
source analysis/.venv/bin/activate
```

### encrypt_image.py

Encrypts an image with both RC4 Drop-256 and AES-128-CTR. Outputs two files
named after the input image.

```bash
python analysis/encrypt_image.py path/to/image.png
# produces: image_rc4.png and image_aes.png
```

### analyze_images.py

Analyzes cipher quality. Pass the original image plus one or two encrypted images.
Computes entropy, chi-squared, correlation, MSE, and PSNR.

```bash
# Single encrypted image
python analysis/analyze_images.py original.png encrypted.png

# Compare two encrypted images side by side
python analysis/analyze_images.py original.png image_rc4.png image_aes.png
```

Output is saved as `single_analysis_output.png` or `comparison_analysis_output.png`.

### benchmark.py

Benchmarks the runtime and throughput of all three cipher implementations
across a range of data sizes.

```bash
# Full benchmark (takes a few minutes)
python analysis/benchmark.py

# Quick smoke test
python analysis/benchmark.py --dry

# Re-render the plot from the last saved results without re-running
python analysis/benchmark.py --replot
```

Output is saved as `benchmark.png`.
