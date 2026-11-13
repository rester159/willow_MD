#!/usr/bin/env python3
"""sorsha_crouch.py: Sorsha's crouched sword swing (her own art was missing:
the crouch pose stood in). Source: data/sorsha/crouch_src.png, two frames
(wind-up, low sweep; facing right) in her player pens, from Gemini's drawing
(data/sorsha/crouch_gemini.png) sampled on its pixel grid. Each frame is cut
into sprites of up to 4 x 4 cells (columns of 32 px from the left, rows of
32 px up from the feet); its feet's middle is placed on her crouch pose's
(data/s4spr/sorsha pose 18), feet on its bottom.
Out: data/sorsha/crouch_tiles.bin (appended after s4_sorsha_tiles in
src/s4spr.s, tile numbers from 798 on) and data/sorsha/crouch_entries.bin
(per frame: u16 tile start, u8 tiles, u8 sprites, then sprites of
{s16 dy, u8 size, u8 tile, s16 dx}, posepack's entry format) for
tools/sorsha_player.py."""
import struct
from PIL import Image
S = 'data/s4spr/sorsha/'; O = 'data/sorsha/'
BASE = len(open(S + 'tiles.bin', 'rb').read()) // 32
pal = struct.unpack('>16H', open(O + 'pal.bin', 'rb').read()[:32])
def rgb3(w): return ((w >> 1) & 7, (w >> 5) & 7, (w >> 9) & 7)
P = [rgb3(w) for w in pal]
P_ = open(S + 'poses.bin', 'rb').read(); NP = 52
t, nt, ns, e = struct.unpack('>HBBH', P_[18 * 6:18 * 6 + 6])
ents = [struct.unpack('>hBBh', P_[NP * 6 + (e + k) * 6:][:6]) for k in range(ns)]
bottom = max(y + 8 * ((sz & 3) + 1) for y, sz, ti, x in ents)
xs = [(x, x + 8 * (((sz >> 2) & 3) + 1)) for y, sz, ti, x in ents]
mid18 = (min(a for a, b in xs) + max(b for a, b in xs)) // 2
im = Image.open(O + 'crouch_src.png').convert('RGBA'); W, H = im.size
cols = [any(im.getpixel((x, y))[3] for y in range(H)) for x in range(W)]
gaps = [x for x in range(W) if not cols[x]]
cut = gaps[len(gaps) // 2]
frames = [im.crop((0, 0, cut, H)), im.crop((cut + 1, 0, W, H))]
tiles = bytearray(); out = b''
for f in frames:
    f = f.crop(f.getbbox()); fw, fh = f.size; px = f.load()
    feet = [x for y in range(fh - 4, fh) for x in range(fw) if px[x, y][3]]
    cx = (min(feet) + max(feet) + 1) // 2
    def pen(x, y):
        if not (0 <= x < fw and 0 <= y < fh) or not px[x, y][3]: return 0
        c = tuple(v // 36 for v in px[x, y][:3])
        return min(range(1, 16), key=lambda k: sum((a - b) ** 2 for a, b in zip(c, P[k])))
    sprs = []; start = len(tiles) // 32
    top = fh - 32 * ((fh + 31) // 32)
    for x0 in range(0, fw, 32):
        for y0 in range(top, fh, 32):
            cw = min(4, (fw - x0 + 7) // 8); y1 = max(y0, 0)
            rows = [r for r in range(y0, y0 + 32, 8) if any(pen(x, y) for x in range(x0, x0 + cw * 8) for y in range(r, r + 8))]
            if not rows: continue
            r0, r1 = rows[0], rows[-1] + 8; ch = (r1 - r0) // 8
            ti = len(tiles) // 32 - start
            for cxk in range(cw):                     # column-major cells
                for cyk in range(ch):
                    for yy in range(8):
                        row = [pen(x0 + cxk * 8 + xx, r0 + cyk * 8 + yy) for xx in range(8)]
                        tiles += bytes(row[j] << 4 | row[j + 1] for j in range(0, 8, 2))
            sprs.append((r0 - fh + bottom, ((cw - 1) << 2) | (ch - 1), ti, x0 - cx + mid18))
    n = len(tiles) // 32 - start
    assert n <= 43 and len(sprs) <= 6, (n, len(sprs))
    out += struct.pack('>HBB', BASE + start, n, len(sprs)) + b''.join(struct.pack('>hBBh', *s) for s in sprs)
open(O + 'crouch_tiles.bin', 'wb').write(bytes(tiles)); open(O + 'crouch_entries.bin', 'wb').write(out)
print('crouch swing: frames', [f.size for f in frames], 'tiles', len(tiles) // 32, 'from', BASE)
