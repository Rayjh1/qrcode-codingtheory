"""Repair a damaged QR code with Reed-Solomon decoding over GF(256).
Usage: python qr_repair.py examples/1_scratches.png
Supports straight (not rotated) QR codes, versions 1-6, byte mode (URLs)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

# ---------- 1. Finite field GF(2^8), modulus x^8+x^4+x^3+x^2+1 ----------
EXP, LOG = [0] * 512, [0] * 256
x = 1
for i in range(255):
    EXP[i] = EXP[i + 255] = x
    LOG[x] = i
    x <<= 1
    if x & 256:
        x ^= 0x11D
def mul(a, b): return EXP[LOG[a] + LOG[b]] if a and b else 0
def div(a, b): return EXP[LOG[a] - LOG[b] + 255] if a else 0
def horner(poly, v):            # coefficients: highest degree first
    y = 0
    for c in poly:
        y = mul(y, v) ^ c
    return y

# ---------- 2. Reed-Solomon ----------
def rs_parity(data, ec):
    g = [1]
    for i in range(ec):         # g(x) = product of (x - a^i)
        g = [a ^ mul(b, EXP[i]) for a, b in zip(g + [0], [0] + g)]
    r = list(data) + [0] * ec
    for i in range(len(data)):
        f = r[i]
        for j, c in enumerate(g):
            r[i + j] ^= mul(c, f)
    return r[-ec:]

def syndromes(word, ec): return [horner(word, EXP[j]) for j in range(ec)]

def berlekamp_massey(S):
    """Error locator Lambda(x), lowest degree first."""
    C, B, L, m, b = [1], [1], 0, 1, 1
    for n in range(len(S)):
        d = S[n]                # discrepancy
        for i in range(1, L + 1):
            if i < len(C):
                d ^= mul(C[i], S[n - i])
        if d == 0:
            m += 1
            continue
        T, f = C[:], div(d, b)
        C += [0] * (len(B) + m - len(C))
        for i, c in enumerate(B):
            C[i + m] ^= mul(f, c)
        if 2 * L <= n:
            L, B, b, m = n + 1 - L, T, d, 1
        else:
            m += 1
    return (C + [0] * L)[:L + 1]

def rs_decode(word, ec):
    n, S = len(word), syndromes(word, ec)
    if not any(S):
        return list(word), [], S, [1]
    lam = berlekamp_massey(S)
    nu = len(lam) - 1
    omega = [0] * ec            # Omega = S * Lambda mod x^ec
    for i in range(ec):
        for j in range(min(i, nu) + 1):
            omega[i] ^= mul(S[i - j], lam[j])
    fixed, errors = list(word), []
    for pos in range(n):        # Chien search
        X = EXP[n - 1 - pos]
        inv = div(1, X)
        if horner(lam[::-1], inv):
            continue
        deriv = [lam[i] if i % 2 else 0 for i in range(1, nu + 1)]
        den = horner(deriv[::-1], inv)
        if not den:
            break
        e = mul(X, div(horner(omega[::-1], inv), den))   # Forney
        fixed[pos] ^= e
        errors.append((pos, e))
    if nu > ec // 2 or len(errors) != nu or any(syndromes(fixed, ec)):
        raise ValueError("too many errors: beyond t = %d" % (ec // 2))
    return fixed, errors, S, lam

# ---------- 3. QR layout ----------
LEVELS = "LMQH"
TABLE = {  # version: (parity per block, number of blocks) for L, M, Q, H
    1: ((7,1),(10,1),(13,1),(17,1)), 2: ((10,1),(16,1),(22,1),(28,1)),
    3: ((15,1),(26,1),(18,2),(22,2)), 4: ((20,1),(18,2),(26,2),(16,4)),
    5: ((26,1),(24,2),(18,4),(22,4)), 6: ((18,2),(16,4),(24,4),(28,4))}
TOTAL = {1: 26, 2: 44, 3: 70, 4: 100, 5: 134, 6: 172}
MASKS = [lambda r,c:(r+c)%2==0, lambda r,c:r%2==0, lambda r,c:c%3==0,
         lambda r,c:(r+c)%3==0, lambda r,c:(r//2+c//3)%2==0,
         lambda r,c:r*c%2+r*c%3==0, lambda r,c:(r*c%2+r*c%3)%2==0,
         lambda r,c:((r+c)%2+r*c%3)%2==0]

def format_cells(n):
    a = [(i,8) for i in range(6)] + [(7,8),(8,8),(8,7)] + [(8,14-i) for i in range(9,15)]
    b = [(8,n-1-i) for i in range(8)] + [(n-15+i,8) for i in range(8,15)]
    return a, b

def format_code(d):             # BCH(15,5) code word
    r = d
    for _ in range(10):
        r = (r << 1) ^ ((r >> 9) * 0x537)
    return ((d << 10) | r) ^ 0x5412

def template(v):
    """-1 = data module, 0/1 = fixed pattern, 2 = format area."""
    n = 17 + 4 * v
    F = [[-1] * n for _ in range(n)]
    for cr, cc in ((3,3), (3,n-4), (n-4,3)):
        for r in range(cr-4, cr+5):
            for c in range(cc-4, cc+5):
                if 0 <= r < n and 0 <= c < n:
                    F[r][c] = int(max(abs(r-cr), abs(c-cc)) not in (2,4))
    for i in range(8, n-8):
        F[6][i] = F[i][6] = int(i % 2 == 0)
    if v > 1:
        for r in range(-2,3):
            for c in range(-2,3):
                F[n-7+r][n-7+c] = int(max(abs(r),abs(c)) != 1)
    for part in format_cells(n):
        for r, c in part:
            F[r][c] = 2
    F[n-8][8] = 1
    return F

def data_path(F):               # the zig-zag reading order
    n, path, right = len(F), [], len(F) - 1
    while right > 0:
        if right == 6:
            right = 5
        for k in range(n):
            r = n-1-k if (right+1) & 2 == 0 else k
            path += [(r,c) for c in (right, right-1) if F[r][c] == -1]
        right -= 2
    return path

def block_sizes(v, level):
    ec, nb = TABLE[v][level]
    short, extra = divmod(TOTAL[v], nb)
    return ec, [short - ec + (i >= nb - extra) for i in range(nb)]

def order(v, level):
    """Interleaving: stream index -> (block, position)."""
    ec, k = block_sizes(v, level)
    return ([(b,i) for i in range(max(k)) for b in range(len(k)) if i < k[b]] +
            [(b,k[b]+i) for i in range(ec) for b in range(len(k))])

def build(v, level, mask, blocks):
    F = template(v)
    n = len(F)
    bits = [blocks[b][i] >> (7-j) & 1 for b,i in order(v,level) for j in range(8)]
    for k, (r,c) in enumerate(data_path(F)):
        F[r][c] = (bits[k] if k < len(bits) else 0) ^ MASKS[mask](r,c)
    code = format_code([1,0,3,2][level] << 3 | mask)
    for part in format_cells(n):
        for i, (r,c) in enumerate(part):
            F[r][c] = code >> i & 1
    return F

def render(M, scale=12):
    size = (len(M) + 8) * scale
    im = Image.new("RGB", (size,size), "white")
    d = ImageDraw.Draw(im)
    for r,row in enumerate(M):
        for c,v in enumerate(row):
            if v:
                x, y = (c+4)*scale, (r+4)*scale
                d.rectangle([x,y,x+scale-1,y+scale-1], fill="black")
    return im

# ---------- 4. Image -> modules -> message ----------
def sample(path):
    im = Image.open(path).convert("RGBA")
    im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("L")
    bw = im.point(lambda p: 255 if p < 128 else 0)
    x0,y0,x1,y1 = bw.getbbox()
    best = None
    for v in TABLE:
        n = 17 + 4*v
        M = [[int(bw.getpixel((int(x0+(c+.5)*(x1-x0)/n), int(y0+(r+.5)*(y1-y0)/n))) > 0)
              for c in range(n)] for r in range(n)]
        F = template(v)
        cells = [(F[r][c], M[r][c]) for r in range(n) for c in range(n) if F[r][c] in (0,1)]
        score = sum(a == b for a,b in cells) / len(cells)
        if not best or score > best[0]:
            best = (score, v, M)
    return best[1], best[2]

def decode(v, M):
    n = len(M)
    dist, d = min((bin(sum(M[r][c] << i for i,(r,c) in enumerate(part)) ^ format_code(d)).count("1"), d)
                  for part in format_cells(n) for d in range(32))
    if dist > 3:
        raise ValueError("format information is destroyed")
    level, mask = [1,0,3,2][d >> 3], d & 7
    bits = [M[r][c] ^ MASKS[mask](r,c) for r,c in data_path(template(v))]
    ec, k = block_sizes(v, level)
    blocks = [[0]*(size+ec) for size in k]
    for s,(b,i) in enumerate(order(v,level)):
        blocks[b][i] = int("".join(str(int(t)) for t in bits[8*s:8*s+8]), 2)
    results = [rs_decode(w, ec) for w in blocks]
    stream = "".join(f"{byte:08b}" for r,size in zip(results,k) for byte in r[0][:size])
    if stream[:4] != "0100":
        raise ValueError("only byte-mode QR codes are supported")
    length = int(stream[4:12], 2)
    text = bytes(int(stream[12+8*i:20+8*i], 2) for i in range(length)).decode("utf-8", "replace")
    return text, level, mask, ec, results

def main(path):
    v, M = sample(path)
    print(f"File: {path}\nVersion {v}, {len(M)}x{len(M)} modules")
    try:
        text, level, mask, ec, results = decode(v, M)
    except ValueError as err:
        print("REPAIR FAILED -", err)
        return
    print(f"Error-correction level {LEVELS[level]}, mask {mask}")
    for b,(word, errors, S, lam) in enumerate(results, 1):
        print(f"\nBlock {b}: RS({len(word)},{len(word)-ec}), t = {ec//2}")
        print(f"  syndromes (first 6): {S[:6]}")
        print(f"  Lambda(x) coefficients: {lam}")
        for pos,e in errors:
            print(f"  fixed codeword {pos:3d}: {word[pos]^e:02X} -> {word[pos]:02X}")
        print(f"  errors corrected: {len(errors)} of max {ec//2}")
    out = Path("clean_" + Path(path).stem + ".png")
    render(build(v, level, mask, [r[0] for r in results])).save(out)
    print(f"\nMessage: {text}\nClean QR saved to {out}")

if __name__ == "__main__":
    main(sys.argv[1]) if len(sys.argv) == 2 else print(__doc__)
