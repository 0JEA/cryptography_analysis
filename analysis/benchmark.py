# John Andres | 1859353
# AUMAT 395
#
# Runtime benchmark comparing three cipher implementations:
#   1. RC4-drop256 in pure Python
#   2. RC4-drop256 via arc4 (C extension)
#   3. AES-128-CTR via cryptography (OpenSSL)
#
# All data is generated in memory, no files written to disk.
#
# CREDIT:
# Thank you Dr. Ha Tran for the directed study and guidance in this class.
# I also used Anthropic's Claude Sonnet 4.6 for consultation.
#
# Libraries: NumPy, Matplotlib, arc4, cryptography
#
# Reference: RC4 algorithm — https://en.wikipedia.org/wiki/RC4
# Reference: AES-CTR mode — https://en.wikipedia.org/wiki/Block_cipher_mode_of_operation#Counter_(CTR)
# Reference: time.perf_counter (Python timing) — https://docs.python.org/3/library/time.html#time.perf_counter
# Reference: Matplotlib docs — https://matplotlib.org/stable/api/index.html

import argparse
import time
import json
import hashlib
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from arc4 import ARC4
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

KEY = b"SAC_STREAM_CIPHER_2026"

# Data sizes to test in megabytes
SIZES_MB = [0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0]

N_TRIALS = 50
RESULTS_FILE = "benchmark_results.json"

C_RC4_PY = "#e08040"
C_RC4_C  = "#d6604d"
C_AES    = "#4dac26"
C_GRID   = "#dddddd"


def rc4_python(data, key):
    # Key scheduling algorithm (KSA)
    S = list(range(256))
    j = 0
    for i in range(256):
        j = (j + S[i] + key[i % len(key)]) & 0xFF
        S[i], S[j] = S[j], S[i]

    # Drop the first 256 bytes (drop-256 scheme)
    i = 0
    j = 0
    for _ in range(256):
        i = (i + 1) & 0xFF
        j = (j + S[i]) & 0xFF
        S[i], S[j] = S[j], S[i]

    # Pseudo-random generation and XOR
    out = bytearray(len(data))
    for idx, byte in enumerate(data):
        i = (i + 1) & 0xFF
        j = (j + S[i]) & 0xFF
        S[i], S[j] = S[j], S[i]
        out[idx] = byte ^ S[(S[i] + S[j]) & 0xFF]

    return bytes(out)


def rc4_c(data, key):
    cipher = ARC4(key)
    cipher.encrypt(b"\x00" * 256)
    return cipher.encrypt(data)


def aes_ctr(data, key):
    aes_key = hashlib.sha256(key).digest()[:16]
    nonce = b"\x00" * 16
    cipher = Cipher(algorithms.AES(aes_key), modes.CTR(nonce), backend=default_backend())
    encryptor = cipher.encryptor()
    return encryptor.update(data) + encryptor.finalize()


def run_benchmark(sizes_mb, n_trials, key=KEY, verbose=True):
    results = []
    rng = np.random.default_rng(42)

    for size_mb in sizes_mb:
        n_bytes = int(size_mb * 1024 * 1024)

        if verbose:
            print(f"  {size_mb:>7.3f} MB  ({n_bytes:,} bytes)  x{n_trials} trials ...", end="", flush=True)

        py_times  = []
        c_times   = []
        aes_times = []

        for _ in range(n_trials):
            data = rng.integers(0, 256, size=n_bytes, dtype=np.uint8).tobytes()

            t0 = time.perf_counter()
            rc4_python(data, key)
            py_times.append(time.perf_counter() - t0)

            t0 = time.perf_counter()
            rc4_c(data, key)
            c_times.append(time.perf_counter() - t0)

            t0 = time.perf_counter()
            aes_ctr(data, key)
            aes_times.append(time.perf_counter() - t0)

        # Convert to milliseconds
        py_mean  = np.mean(py_times)  * 1000
        py_std   = np.std(py_times)   * 1000
        c_mean   = np.mean(c_times)   * 1000
        c_std    = np.std(c_times)    * 1000
        aes_mean = np.mean(aes_times) * 1000
        aes_std  = np.std(aes_times)  * 1000

        if verbose:
            print(f"  RC4-Py {py_mean:7.2f} ms ± {py_std:.2f} | RC4-C {c_mean:7.2f} ms ± {c_std:.2f} | AES {aes_mean:7.2f} ms ± {aes_std:.2f}")

        results.append({
            "size_mb":  size_mb,
            "py_mean":  py_mean,  "py_std":  py_std,
            "c_mean":   c_mean,   "c_std":   c_std,
            "aes_mean": aes_mean, "aes_std": aes_std,
        })

    return results


def plot_results(results, n_trials, out="benchmark.png", dpi=300):
    plt.rcParams.update({
        "figure.facecolor":  "white",
        "axes.facecolor":    "white",
        "axes.edgecolor":    "#555555",
        "axes.spines.top":   False,
        "axes.spines.right": False,
        "grid.color":        C_GRID,
        "grid.linewidth":    0.6,
        "font.family":       "DejaVu Sans",
        "font.size":         10,
        "axes.titlesize":    11,
        "axes.labelsize":    10,
    })

    sizes    = [r["size_mb"]  for r in results]
    py_mean  = np.array([r["py_mean"]  for r in results])
    py_std   = np.array([r["py_std"]   for r in results])
    c_mean   = np.array([r["c_mean"]   for r in results])
    c_std    = np.array([r["c_std"]    for r in results])
    aes_mean = np.array([r["aes_mean"] for r in results])
    aes_std  = np.array([r["aes_std"]  for r in results])

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("Encryption Runtime: RC4-drop256 vs AES-128-CTR", fontsize=13, fontweight="bold", y=1.02)

    fmt = ticker.FuncFormatter(lambda v, _: f"{v:g}")

    # Left plot: runtime vs data size
    ax = axes[0]

    ax.plot(sizes, py_mean,  color=C_RC4_PY, linewidth=1.8, linestyle="--", label="RC4-drop256 (Python)")
    ax.plot(sizes, c_mean,   color=C_RC4_C,  linewidth=1.8, linestyle="-",  label="RC4-drop256 (C / arc4)")
    ax.plot(sizes, aes_mean, color=C_AES,    linewidth=1.8, linestyle="-",  label="AES-128-CTR (OpenSSL + AES-NI)")

    # Shaded ±1 SD bands
    ax.fill_between(sizes, np.maximum(py_mean  - py_std,  py_mean  * 0.01), py_mean  + py_std,  color=C_RC4_PY, alpha=0.15)
    ax.fill_between(sizes, np.maximum(c_mean   - c_std,   c_mean   * 0.01), c_mean   + c_std,   color=C_RC4_C,  alpha=0.15)
    ax.fill_between(sizes, np.maximum(aes_mean - aes_std, aes_mean * 0.01), aes_mean + aes_std, color=C_AES,    alpha=0.15)

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Data size (MB)")
    ax.set_ylabel("Time (ms)")
    ax.set_title("Runtime vs Data Size (log-log)")
    ax.grid(True, which="major", alpha=0.45, linewidth=0.7)
    ax.legend(fontsize=8)
    ax.xaxis.set_major_formatter(fmt)
    ax.yaxis.set_major_formatter(fmt)

    # Right plot: throughput vs data size
    ax2 = axes[1]

    py_tp  = [size / (ms / 1000) for size, ms in zip(sizes, py_mean)]
    c_tp   = [size / (ms / 1000) for size, ms in zip(sizes, c_mean)]
    aes_tp = [size / (ms / 1000) for size, ms in zip(sizes, aes_mean)]

    ax2.plot(sizes, py_tp,  color=C_RC4_PY, linewidth=1.8, linestyle="--", label="RC4-drop256 (Python)")
    ax2.plot(sizes, c_tp,   color=C_RC4_C,  linewidth=1.8, linestyle="-",  label="RC4-drop256 (C / arc4)")
    ax2.plot(sizes, aes_tp, color=C_AES,    linewidth=1.8, linestyle="-",  label="AES-128-CTR (OpenSSL + AES-NI)")

    # Annotate the lowest Python throughput point
    py_tp_min   = min(py_tp)
    py_tp_min_x = sizes[py_tp.index(py_tp_min)]
    ax2.annotate(
        f"{py_tp_min:.1f} MB/s",
        xy=(py_tp_min_x, py_tp_min),
        xytext=(py_tp_min_x * 3, py_tp_min * 1.6),
        fontsize=7,
        color=C_RC4_PY,
        arrowprops=dict(arrowstyle="->", color=C_RC4_PY, lw=0.8),
    )

    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlabel("Data size (MB)")
    ax2.set_ylabel("Throughput (MB/s)")
    ax2.set_title("Throughput vs Data Size (log-log)")
    ax2.grid(True, which="major", alpha=0.45, linewidth=0.7)
    ax2.legend(fontsize=8)
    ax2.xaxis.set_major_formatter(fmt)
    ax2.yaxis.set_major_formatter(fmt)

    total_trials = len(results) * n_trials
    note = (
        f"{total_trials:,} trials total ({n_trials} per size), each on a fresh random buffer in memory. "
        f"Times are wall-clock (time.perf_counter), averaged over all trials; shaded bands show ±1 SD."
    )
    fig.text(0.5, -0.05, note, ha="center", va="top", fontsize=8, color="#333333",
             bbox=dict(boxstyle="round,pad=0.5", facecolor="#f5f5f5", edgecolor="#cccccc", linewidth=0.8))

    plt.tight_layout()
    plt.savefig(out, dpi=dpi, bbox_inches="tight", facecolor="white")
    print(f"Saved: {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RC4 vs AES runtime benchmark")
    parser.add_argument("--dry",    action="store_true", help="Quick smoke test (2 sizes, 3 trials)")
    parser.add_argument("--replot", action="store_true", help="Re-render plot from saved results without rerunning")
    parser.add_argument("--out",    default="benchmark.png", help="Output plot filename")
    parser.add_argument("--dpi",    type=int, default=300,   help="Output DPI (default 300)")
    args = parser.parse_args()

    if args.replot:
        print(f"Loading saved results from {RESULTS_FILE} ...")
        with open(RESULTS_FILE) as f:
            results = json.load(f)
        n_trials = results[0].get("n_trials", N_TRIALS)
        plot_results(results, n_trials, out=args.out, dpi=args.dpi)
    else:
        if args.dry:
            sizes    = [0.001, 0.01]
            n_trials = 3
            print("[DRY RUN] 2 sizes x 3 trials")
        else:
            sizes    = SIZES_MB
            n_trials = N_TRIALS
            print(f"Benchmark config:")
            print(f"  Sizes:   {', '.join(f'{s} MB' for s in sizes)}")
            print(f"  Trials:  {n_trials} per size ({len(sizes) * n_trials} total)")
            print(f"  Memory:  all data in-memory, no disk writes\n")

        print("Running...")
        results = run_benchmark(sizes, n_trials)

        for r in results:
            r["n_trials"] = n_trials

        if not args.dry:
            with open(RESULTS_FILE, "w") as f:
                json.dump(results, f, indent=2)
            print(f"Results saved: {RESULTS_FILE}")

        plot_results(results, n_trials, out=args.out, dpi=args.dpi)
