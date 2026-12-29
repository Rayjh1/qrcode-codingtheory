# QR repair lab

## Python
    pip install -r requirements.txt
    python qr_repair.py examples/1_scratches.png     # prints the steps, saves clean_1_scratches.png
    python make_examples.py                          # regenerates the examples

## Dashboard on Cloudflare Workers
    npx wrangler login
    npx wrangler deploy

To try it locally: `npx wrangler dev`. (Opening index.html directly works for uploads, but not the example buttons.)
The site runs the algorithms in the browser (public/qr.js, a JavaScript port of qr_repair.py). Python does not run on the site.

## Presentation script (about 3 minutes)
1. Press "original": all syndromes are zero, so there are no errors.
2. Press "scratches", tick "Step by step", then Repair and "Next step". Explain each stage.
3. Point at the meters: each block can fix at most t = 11 bytes (n - k = 22).
4. Press "beyond limit": the decoder refuses, which shows the limit of the code.

## The theory
- A symbol is one byte, an element of GF(2^8). One byte with 1 or 8 wrong bits counts as one error.
- QR version 5-H has 4 blocks, RS(33,11) twice and RS(34,12) twice. Each corrects 11 errors.
- Blocks are interleaved, so one big stain is shared between them.
- Format information is protected separately by a BCH(15,5) code.
- If the damaged positions are known (erasures), RS can do better: 2*errors + erasures <= n - k. This project corrects errors at unknown positions only.
- Far beyond t, a decoder can in rare cases return a wrong codeword. That is a property of the code.

## Limits
Images must be straight (screenshots or digital images, not tilted photos), with a light background,
QR versions 1-6, byte mode.
