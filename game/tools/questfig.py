#!/usr/bin/env python3
"""questfig.py: Sorsha's figure on her world map (Sorsha's Quest): two
frames like Willow's and Madmartigan's map figures (standing, sword raised),
swapped with the chapter disc's blink. Source: data/quest/qfig_src.png
(user, 2026-11-12: "use 1": Gemini candidate 1, data/quest/qfig_gemini.png,
reduced to game pixels by out/audit/sorsha_mapfig; both frames side by
side, transparent background). Each 8 x 8 cell takes the map palette line that
shows it best; a column's runs of one line are one sprite (the map uses all four lines).
Out: data/quest/qfig_tiles.bin, qfig_spr.bin (per frame: count, then
{dy, size << 8, line << 13 | tile, dx} around the feet's middle);
data/quest/quest.h gets QFIG_TILES."""
import struct
from PIL import Image
O = 'data/quest/'
mp = struct.unpack('>64H', open('data/intro/map_pal.bin', 'rb').read())
# Her map's line 0 pens 1, 6, 7, 8, 12 and 15 show no map tile (checked over
# its words, chapter differences and blinking cells): they take the six
# figure colours the map's lines show worst (count x error), set while her
# map is up (src/quest.c QFIG_PAL).
FREE = (1, 6, 7, 8, 12, 15)
mp = list(mp)
def rgb(w): return ((w >> 1) & 7, (w >> 5) & 7, (w >> 9) & 7)
def d(a, b):
    # RGB distance + the red-green balance (skin and auburn must not turn olive)
    return sum((x - y) ** 2 for x, y in zip(a, b)) + 3 * ((a[0] - a[1]) - (b[0] - b[1])) ** 2
im = Image.open(O + 'qfig_src.png').convert('RGBA')
from collections import Counter
fc = Counter(((p[0] // 36), (p[1] // 36), (p[2] // 36)) for p in im.getdata() if p[3])
# greedy: each free pen takes the figure colour that most lowers the whole
# figure's error with every 8 x 8 cell on its best line
fw0, fh0 = im.size; ip = im.load()
cells = []
for y0 in range(0, fh0, 8):
    for x0 in range(0, fw0, 8):
        cc = Counter(((ip[x, y][0] // 36), (ip[x, y][1] // 36), (ip[x, y][2] // 36))
                     for y in range(y0, min(y0 + 8, fh0)) for x in range(x0, min(x0 + 8, fw0)) if ip[x, y][3])
        if cc: cells.append(cc)
def total(pal):
    lines = [[rgb(pal[l * 16 + k]) for k in range(1, 16) if pal[l * 16 + k] or not (l == 0 and k in FREE)] or [(0, 0, 0)] for l in range(4)]
    return sum(min(sum(n * min(d(c, q) for q in lines[l]) for c, n in cc.items()) for l in range(4)) for cc in cells)
for k in FREE: mp[k] = 0
pick = []
for k in FREE:
    best = min((c for c in fc if c not in pick), key=lambda c: total(mp[:k] + [c[0] << 1 | c[1] << 5 | c[2] << 9] + mp[k + 1:]))
    pick.append(best); mp[k] = best[0] << 1 | best[1] << 5 | best[2] << 9
print('line 0 pens', dict(zip(FREE, pick)), 'error', total(mp))
W, H = im.size
cols = [any(im.getpixel((x, y))[3] for y in range(H)) for x in range(W)]
gap = [x for x in range(W) if not cols[x]]
mid = gap[len(gap) // 2]
frames = [im.crop((0, 0, mid, H)), im.crop((mid + 1, 0, W, H))]
tiles = bytearray(); spr = b''; used = []
for f in frames:
    fw, fh = f.size
    px = f.load()
    feet = [x for y in range(fh - 6, fh) for x in range(fw) if px[x, y][3]]
    cx = (min(feet) + max(feet) + 1) // 2      # the feet's middle: both frames stand on the same spot
    ents = []
    top = fh - 8 * ((fh + 7) // 8)
    def cpix(x0, y0):
        return [(x, y) for y in range(y0, y0 + 8) for x in range(x0, x0 + 8)
                if 0 <= x < fw and 0 <= y < fh and px[x, y][3]]
    def col(x, y): return rgb(((px[x, y][0] // 36) << 1) | ((px[x, y][1] // 36) << 5) | ((px[x, y][2] // 36) << 9))
    def best_line(cells): return min(range(4), key=lambda l: sum(min(d(col(x, y), rgb(mp[l * 16 + k])) for k in range(1, 16)) for x, y in cells))
    def perr(x, y, l): return min(d(col(x, y), rgb(mp[l * 16 + k])) for k in range(1, 16))
    def pen(x, y, l): return min(range(1, 16), key=lambda k: d(col(x, y), rgb(mp[l * 16 + k])))
    def emit(x0, y0, n, line, keep):
        base = len(tiles) // 32
        for c in range(n):
            for yy in range(8):
                row = []
                for xx in range(8):
                    x, y = x0 + xx, y0 + c * 8 + yy
                    row.append(pen(x, y, line) if 0 <= x < fw and 0 <= y < fh and px[x, y][3] and keep(x, y) else 0)
                tiles.extend(row[j] << 4 | row[j + 1] for j in range(0, 8, 2))
        used.append(line)
        ents.append(struct.pack('>hHHh', y0 - fh, (n - 1) << 8, line << 13 | base, x0 - cx))
    for x0 in range(0, fw, 8):
        # per cell: one line, or two overlapping sprites (each pixel on the
        # line that shows it better) when that is clearly closer; runs of
        # one-line cells of the same line are one sprite (up to 4 tall)
        plan = []
        for y0 in range(top, fh, 8):
            cells = cpix(x0, y0)
            if not cells: continue
            e1 = {l: sum(perr(x, y, l) for x, y in cells) for l in range(4)}
            l1 = min(e1, key=e1.get)
            pair = min(((a, b) for a in range(4) for b in range(a + 1, 4)),
                       key=lambda ab: sum(min(perr(x, y, ab[0]), perr(x, y, ab[1])) for x, y in cells))
            e2 = sum(min(perr(x, y, pair[0]), perr(x, y, pair[1])) for x, y in cells)
            plan.append((y0, (l1,) if e2 > e1[l1] * 0.6 else pair))
        i = 0
        while i < len(plan):
            y0, ls = plan[i]
            if len(ls) == 2:
                a, b = ls
                emit(x0, y0, 1, a, lambda x, y, a=a, b=b: perr(x, y, a) <= perr(x, y, b))
                emit(x0, y0, 1, b, lambda x, y, a=a, b=b: perr(x, y, a) > perr(x, y, b))
                i += 1; continue
            n = 1
            while i + n < len(plan) and n < 4 and plan[i + n][1] == ls and plan[i + n][0] == y0 + 8 * n: n += 1
            emit(x0, y0, n, ls[0], lambda x, y: True)
            i += n
    spr += struct.pack('>H', len(ents)) + b''.join(ents)
nt = len(tiles) // 32
open(O + 'qfig_tiles.bin', 'wb').write(bytes(tiles)); open(O + 'qfig_spr.bin', 'wb').write(spr)
h = [l for l in open(O + 'quest.h').read().splitlines() if not l.startswith('#define QFIG_')]
open(O + 'quest.h', 'w').write('\n'.join(h + ['#define QFIG_TILES %d' % nt, '#define QFIG_PAL { ' + ', '.join('0x%04X' % mp[k] for k in FREE) + ' }', '#define QFIG_PENS { ' + ', '.join(str(k) for k in FREE) + ' }']) + '\n')
print('figure: frames', [f.size for f in frames], 'lines', used, 'tiles', nt)
