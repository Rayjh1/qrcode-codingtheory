"""Creates the damaged QR examples (version 5, level H, 4 blocks, t = 11)."""
import random
from pathlib import Path
from PIL import ImageDraw
from qr_repair import *

URL = "https://en.wikipedia.org/wiki/QR_code"
ec, k = block_sizes(5, 3)
data = URL.encode()
bits = "0100" + f"{len(data):08b}" + "".join(f"{b:08b}" for b in data) + "0000"
words = [int(bits[i:i+8], 2) for i in range(0, len(bits), 8)]
words += [236 if i % 2 == 0 else 17 for i in range(sum(k) - len(words))]
blocks, p = [], 0
for size in k:
    blocks.append(words[p:p+size] + rs_parity(words[p:p+size], ec))
    p += size
clean = render(build(5, 3, 2, blocks))

def rect(d, c, r, w, h, color):   # units are modules
    d.rectangle([(c+4)*12, (r+4)*12, (c+4+w)*12-1, (r+4+h)*12-1], fill=color)

def scratches(d):
    for a,b in (((10,8),(36,27)), ((12,34),(34,10))):
        d.line([tuple((v+4)*12 for v in a), tuple((v+4)*12 for v in b)], fill="white", width=14)
def sticker(d): rect(d, 17, 15, 11, 11, "white")
def blot(d): d.ellipse([250, 260, 400, 390], fill="black")
def noise(d):
    for _ in range(55):
        rect(d, random.randrange(9,36), random.randrange(9,36), 1, 1, random.choice(["black","white"]))
def torn(d):
    rect(d, 25, 9, 12, 9, "white")
    rect(d, 9, 26, 9, 8, "black")
def destroyed(d): rect(d, 9, 9, 27, 20, "white")

random.seed(7)
for out in ("examples", "public/examples"):
    Path(out).mkdir(parents=True, exist_ok=True)
for name, damage in [("0_original",None), ("1_scratches",scratches), ("2_sticker",sticker),
                     ("3_ink_blot",blot), ("4_noise",noise), ("5_torn",torn),
                     ("6_beyond_limit",destroyed)]:
    im = clean.copy()
    if damage:
        damage(ImageDraw.Draw(im))
    for out in ("examples", "public/examples"):
        im.save(f"{out}/{name}.png")
