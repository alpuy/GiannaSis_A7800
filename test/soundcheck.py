"""Compares what POKEY plays with what the C64 player asked the SID to play, tick by tick.

usage: soundcheck.py giana.a78 giana.json [LEVEL...]     level 0 = title screen
"""
import sys
from collections import Counter
from a78 import A78, C
from speed import bot


def check(fn, sym, level, frames=2400):
    n, waves, bad, first, count = Counter(), Counter(), Counter(), {}, [0]

    def each(a):
        if a.i('snaps').value == count[0]:
            return
        count[0] = a.i('snaps').value
        m = bytes((C.c_uint8 * 65536).in_dll(a.l, 'snap'))
        pk = m[0x450:0x460]
        want = []
        for v in range(3):
            r = m[0x1b40 + 7 * v:0x1b47 + 7 * v]
            f, vol = (r[0] | r[1] << 8) * 985248 / 2**24, m[0x1dcc + v]
            if vol and r[4] & 0x80 and m[0x1b57] >> v & 1:   # filtered noise: pitch follows the cutoff
                f = 63920 / (31 - (m[0x1b56] >> 3) + 1) / 16
            if vol:
                waves['%02x' % (r[4] & 0xfe)] += 1
                want.append((r[4] >> 7, f, vol))
        have = []
        if pk[3] & 15:
            have.append((0, 1789772 / 2 / ((pk[0] | pk[2] << 8) + 7), pk[3] & 15))
        for j in 4, 6:
            if pk[j + 1] & 15:
                noise = pk[j + 1] < 0xa0
                have.append((int(noise), 63920 / (pk[j] + 1) / (16 if noise else 2), pk[j + 1] & 15))
        n['ticks'] += 1
        rest = list(have)
        for noise, f, vol in want:
            best = None
            for h in rest:
                if h[0] == noise:
                    e = abs(h[1] / max(f, 1) - 1) if not noise else abs(min(h[1], 3995) / min(max(f, 1), 3995) - 1)
                    if best is None or e < best[0]:
                        best = e, h
            if best is None:
                kind = 'voice not played'
            else:
                rest.remove(best[1])
                if best[0] < (.35 if noise else .03):
                    n['ok'] += 1
                    continue
                kind = 'noise pitch' if noise else 'tone pitch'
            bad[kind] += 1
            first.setdefault(kind, []).append((a.n, noise, round(f), vol, [(w[0], round(w[1]), w[2]) for w in want], [(x[0], round(x[1]), x[2]) for x in have]))
        if rest:
            bad['extra sound'] += 1
            first.setdefault('extra sound', []).append((a.n, rest, want))

    def setup(a):
        a.i('snpc', C.c_uint16).value = a.lab['render']
    if level:
        bot(fn, sym, level, frames, each, setup)
    else:
        a = A78(fn, sym)
        setup(a)
        a.keys('-')
        for _ in range(frames):
            a.frame()
            each(a)
    print('level' if level else 'title', level, dict(n), 'waves', dict(waves), 'bad', dict(bad))
    for k, v in first.items():
        print('   ', k, v[:3], v[-1])


if __name__ == '__main__':
    for x in sys.argv[3:] or (0, 1, 4):
        check(sys.argv[1], sys.argv[2], int(x))
