# QR repair lab

A website that repairs damaged QR codes and shows you how it does it.

A QR code carries extra "parity" bytes next to its message. With Reed-Solomon coding, those extra bytes
can locate and correct damaged ones. This site makes each step of that visible.

## How to use it
Open the project's web link. There is nothing to install.

1. Choose a code: press an example button, or use **Upload a QR image**.
2. Press **Repair**.
3. Watch the bytes being fixed, then read the recovered message and scan the clean QR code.

To go slowly, tick **Step by step** before pressing Repair, then press **Next step** each time.
The **Speed** slider controls the automatic animation.

## What you see on screen
| Part | Meaning |
|---|---|
| Damaged code | The grid read from your image |
| Yellow | The byte being worked on |
| Red | A module that was wrong and has been flipped |
| Green | A module in a repaired byte that was already correct, or any module once the byte is done |
| Errors fixed | Number of bytes corrected so far |
| Block meters | Errors fixed in each block, out of the limit t |
| Repaired code | A clean QR code rebuilt from the corrected bytes |

## The five stages
1. **Read grid**: turn the image into black and white squares.
2. **Syndromes**: test each block. All zeros means no errors.
3. **Find locations**: Berlekamp-Massey and Chien search find the damaged bytes.
4. **Fix values**: Forney's formula gives the correction, applied with XOR.
5. **Read message**: decode the text or URL.

## Examples
| Button | What happens |
|---|---|
| original | No damage, nothing to fix |
| scratches, sticker, ink blot, noise, torn | Damaged, but repairable |
| beyond limit | Too much damage, so the site reports failure |

In these examples each of the 4 blocks can correct at most **t = 11** wrong bytes.

## Using your own image
- Use a straight screenshot or digital image with a light background. Tilted camera photos will not work.
- Supported: QR versions 1-6 (up to 41 x 41 squares) containing text or a URL in byte mode.
- Your image stays in your browser. It is not uploaded to a server.
- Only open a recovered link if you trust where the QR code came from.

## Optional: run it in Python
With the project files and Python installed:

    pip install -r requirements.txt
    python qr_repair.py examples/1_scratches.png

It prints each block's syndromes and corrections, and saves a clean QR image.
