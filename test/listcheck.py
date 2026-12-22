"""Checks every finished display list against the live screen: each visible character must be drawn once,
at the right place, with a palette that suits it, and nothing else may be drawn from the screen.

usage: listcheck.py giana.a78 giana.json [LEVEL...]
"""
import multiprocessing
import sys
from collections import Counter
from a78 import C
from speed import bot

FB, MAP, MTAB = 0x5C00 + 200, 0x4000, 0x1a00


def check(job):
    fn, sym, level = job
    err, seen, where, count = Counter(), [0], [], [0]
    last = {}

    def setup(a):
        a.i('snpc', C.c_uint16).value = a.lab['fx'] - 3     # inc READY / rts at the end of render

    def each(a):
        if a.i('snaps').value == count[0]:
            return
        count[0] = a.i('snaps').value       # memory at the end of the last picture
        m = bytes((C.c_uint8 * 65536).in_dll(a.l, 'snap'))

        def z(name):
            return m[0x2000 + a.lab[name]]
        if z('SPLIT') != 2 or m[0x2231]:
            return
        seen[0] += 1
        shift, fine, bb = z('SHIFT'), z('FINE'), z('BB')
        for r in range(5, 25):
            p = 0x6800 + 2400 * bb + r * 96
            cells = {}
            n = 0
            while m[p + 1] & 0x5f:
                n += 1
                if n > 30:
                    err['no terminator'] += 1
                    break
                if m[p + 1] & 0x1f:
                    p += 4
                    continue
                g, w, pal, x = m[p] | m[p + 2] << 8, 32 - (m[p + 3] & 31), m[p + 3] >> 5, m[p + 4]
                p += 5
                for i in range(w):
                    xx = (x + 4 * i) & 255
                    if xx < 160 or xx > 252:
                        cells.setdefault(xx, []).append((g + i, pal))
            for c in range(41):
                xx = (fine + 4 * c) & 255
                if not (xx < 160 or xx > 252):
                    continue
                at = FB + (r - 5) * 40 + shift + c if c < 40 else MAP + (r - 5) * 256 + (m[0x2061] + 1 & 255)
                mask = m[MTAB + m[at]]
                got = cells.pop(xx, [])
                kind = None
                if mask == 0xff:
                    if any(m[MTAB + m[q]] != 0xff for q, _ in got):
                        kind = 'garbage'
                elif not got:
                    kind = 'missing'
                elif len(got) > 1 or got[0][0] != at:
                    kind = 'wrong cell'
                elif not mask >> got[0][1] & 1:
                    kind = 'palette'
                key = r, at
                if kind:
                    last[key] = last.get(key, 0) + 1
                    if last[key] > 8 or kind in ('garbage', 'wrong cell', 'no terminator'):
                        err[kind] += 1          # late palettes are repaired within a few pictures
                        where.append((a.n, r, c, kind))
                else:
                    last.pop(key, None)
            if cells:
                err['misaligned'] += 1
                where.append((a.n, r, sorted(cells)[:3]))
    bot(fn, sym, level, 2000, each, setup)
    return level, seen[0], dict(err), where[:4]


if __name__ == '__main__':
    levels = [int(x) for x in sys.argv[3:]] or range(1, 34)
    with multiprocessing.Pool() as p:
        r = p.map(check, [(sys.argv[1], sys.argv[2], x) for x in levels], 1)
    for x in r:
        if x[2] or not x[1]:
            print('level %d: %d pictures, errors %s, first %s' % x)
    print(sum(x[1] for x in r), 'pictures checked,', sum(sum(x[2].values()) for x in r), 'errors')
    sys.exit(any(x[2] for x in r))
