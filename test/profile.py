"""Where do the cycles go? usage: profile.py giana.a78 giana.json LEVEL   (average cycles per frame by routine)"""
import bisect
import sys
from collections import Counter
from a78 import C
from speed import bot

FR = 1900
snap = []


def each(a):
    if a.n == 400:
        snap.append(bytes((C.c_uint32 * (8 * 65536)).in_dll(a.l, 'pcy')))


a = bot(sys.argv[1], sys.argv[2], int(sys.argv[3]), FR, each)
new = (C.c_uint32 * (8 * 65536)).in_dll(a.l, 'pcy')
old = memoryview(snap[0]).cast('I')
names = sorted((v, n) for n, v in a.lab.items() if 0x8000 <= v and not n.startswith(('G_', 'M_')))
ram = [x for x in sorted((v, n) for n, v in a.lab.items() if 0x7b00 <= v < 0x8000)
       if not (len(x[1]) == 3 and x[1][0] == 'p')]
eng = [x for x in names if x[0] >= 0xf000]
keys = [x[0] for x in eng]
g0 = sorted((a.lab[n], n) for n in ('anim', 'coll'))
acc = Counter()
for b in range(8):
    for p in range(0x4000, 0x10000):
        v = new[b * 65536 + p] - old[b * 65536 + p]
        if not v:
            continue
        if p < 0x8000:
            k = ram[bisect.bisect([x[0] for x in ram], p) - 1][1]
        elif p >= 0xf000:
            k = eng[bisect.bisect(keys, p) - 1][1]
        elif b == 2 and p < 0xc000:
            k = 'music(C64)' if p < 0xa000 else 'sound'
        else:
            w = a.where(p)
            k = 'game(C64)' if w.startswith('c64') else w.split('+')[0]
        acc[k] += v
t = sum(acc.values())
print('level', sys.argv[3], 'cycles/frame', t // (FR - 400))
print('  '.join('%s %d' % (k, v / (FR - 400)) for k, v in acc.most_common(38)))
