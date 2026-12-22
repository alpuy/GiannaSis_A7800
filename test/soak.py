"""Plays random input for a long time and reports crashes, stray memory accesses and DMA overruns.

usage: soak.py giana.a78 giana.json SEED FRAMES
"""
import random
import sys
from a78 import A78, C

fn, sym, seed, frames = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
random.seed(seed)
a = A78(fn, sym)
a.rompoke(0x821, random.randrange(32))      # start level
a.keys('-')
MOVES = ['R', 'RU', 'RF', 'R', 'L', 'U', 'D', 'F', 'RG', '-', 'RU', 'RUF', 'S', 'DR']
for k in range(frames):
    if k % random.choice((7, 15, 40)) == 0:
        a.keys(random.choice(MOVES))
    if not a.frame():
        break
bad = a.i('badad', C.c_uint16).value
print('seed', seed, 'frames', a.n, 'stray access', hex(bad), a.where(a.i('badpc', C.c_uint16).value) if bad else '-',
      'lowest SP', hex(a.i('minS').value), 'lines over DMA budget', a.i('overdma').value)
sys.exit(a.n != frames or bad != 0)
