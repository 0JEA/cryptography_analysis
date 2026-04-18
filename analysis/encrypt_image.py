# John Andres | 1859353
# AUMAT 395
#
# Script to encrypt test images with RC4 and AES
# Generates output files to be tested in the analysis script.
#
# CREDIT:
# Thank you Dr. Ha Tran for the directed study and guidance in this class.
# I also used Anthropic's Claude Sonnet 4.6 for consultation.
#
# Libraries: NumPy, Pillow, arc4, cryptography
#
# Reference: RC4 Drop-256 — https://en.wikipedia.org/wiki/RC4#Fluhrer,_Mantin_and_Shamir_attack
# Reference: AES-CTR mode — https://en.wikipedia.org/wiki/Block_cipher_mode_of_operation#Counter_(CTR)
# Reference: cryptography library docs — https://cryptography.io/en/latest/hazmat/primitives/symmetric-encryption/
# Reference: arc4 library — https://pypi.org/project/arc4/

import os
import sys
import hashlib
import numpy as np
from PIL import Image
from arc4 import ARC4
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend

KEY = b"SAC_STREAM_CIPHER_2026"
BLOCK_SIZE = 16


def generate_aes_counter(block_id):
    # Creates a 16-byte counter block for AES-CTR mode.
    # use bitwise shifts and the 255 mask to isolate 8-bit bytes
    # from the 32-bit block ID.
    ctr = bytearray(16)
    ctr[0] = (block_id >> 24) & 255
    ctr[1] = (block_id >> 16) & 255
    ctr[2] = (block_id >> 8) & 255
    ctr[3] = block_id & 255
    return bytes(ctr)


def process_images(image_path):
    stem = os.path.splitext(os.path.basename(image_path))[0]


    # RC4 drop
    original_image = Image.open(image_path).convert("RGBA")
    pixels = np.array(original_image, dtype=np.uint8)
    image_h, image_w = pixels.shape[:2]

    rc4_pixels = pixels.copy()
    flat_rgb_bytes = rc4_pixels[:, :, :3].flatten()

    rc4_cipher = ARC4(KEY)

    # Drop the first 256 bytes (drop-256 scheme)
    rc4_cipher.encrypt(b"\x00" * 256)

    encrypted_rgb_bytes = rc4_cipher.encrypt(flat_rgb_bytes.tobytes())
    encrypted_rgb_array = np.frombuffer(encrypted_rgb_bytes, dtype=np.uint8)

    rc4_pixels[:, :, :3] = encrypted_rgb_array.reshape(image_h, image_w, 3)

    # Alpha stays untouched at 255
    Image.fromarray(rc4_pixels).save(f"{stem}_rc4.png")
    print(f"Saved {stem}_rc4.png")

    # --- AES-128-CTR Encryption ---

    aes_key = hashlib.sha256(KEY).digest()[:16]
    blocks_x = (image_w + BLOCK_SIZE - 1) // BLOCK_SIZE
    blocks_y = (image_h + BLOCK_SIZE - 1) // BLOCK_SIZE

    aes_pixels = pixels.copy()
    total_blocks = blocks_x * blocks_y

    for bid in range(total_blocks):
        brow = bid // blocks_x
        bcol = bid % blocks_x

        x = bcol * BLOCK_SIZE
        y = brow * BLOCK_SIZE

        bw = min(BLOCK_SIZE, image_w - x)
        bh = min(BLOCK_SIZE, image_h - y)

        block = aes_pixels[y : y + bh, x : x + bw].flatten()

        cipher = Cipher(
            algorithms.AES(aes_key),
            modes.CTR(generate_aes_counter(bid)),
            backend=default_backend(),
        )
        encryptor = cipher.encryptor()

        enc_block_bytes = encryptor.update(block.tobytes()) + encryptor.finalize()
        enc_block_array = np.frombuffer(enc_block_bytes, dtype=np.uint8)

        aes_pixels[y : y + bh, x : x + bw] = enc_block_array.reshape(bh, bw, 4)

        # Restore the alpha channel for display purposes
        aes_pixels[y : y + bh, x : x + bw, 3] = 255

    Image.fromarray(aes_pixels).save(f"{stem}_aes.png")
    print(f"Saved {stem}_aes.png")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Error: Please provide an image filename.")
        print("Usage: python make_encrypted_images.py path/to/image.jpg")
        sys.exit(1)

    user_image_path = sys.argv[1]
    process_images(user_image_path)
