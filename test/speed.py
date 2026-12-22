"""Speed of the game logic (percent of the C64) and pictures per second, level by level.

usage: speed.py giana.a78 giana.json [LEVEL...]    Runs the levels in parallel with a simple bot.
"""
import multiprocessing
import sys
from a78 import A78, C


def bot(fn, sym, level, frames, each=None, setup=None):
    a = A78(fn, sym)
    a.rompoke(0x821, level - 1)
    a.rompoke(0x2971, 0x60)                 # enemies cannot kill
    a.rompoke(0x297d, 0x60)
    if setup:
        setup(a)
    a.keys('-')
    col = since = 0
    for k in range(frames):
        if k == 60:
            a.keys('F')
        if k == 75:
            a.keys('-')
        if k > 330:
            a.keys('R' + ('U' if k % 70 < 30 else '') + ('F' if k % 40 < 4 else ''))
            if a.g(0x431) == 0:
                if a.g(0x5f5) > 0xd4:       # fell into a pit: lift
                    a.mem[0x23f5] = 0x60
                    a.mem[0x2057] = 0
                if a.g(0x21) != col:
                    col, since = a.g(0x21), k
                elif k - since > 90:        # stuck: lift
                    a.mem[0x23f5] = 0x48
                    since = k
        if not a.frame():
            break
        if each:
            each(a)
    return a


def measure(job):
    fn, sym, level = job
    n = [0, 0, 0]
    old = [None, 0]

    def setup(a):
        a.i('bp', C.c_uint16).value = a.lab['logic']

    def each(a):
        hits, buf = a.i('bphit').value, a.z('BB')
        if a.g(0x431) == 0 and a.z('SPLIT') == 2 and old[0] is not None:
            n[0] += 1
            n[1] += hits - old[0]
            n[2] += buf != old[1]
        old[:] = hits, buf
    a = bot(fn, sym, level, 2000, each, setup)
    bad = a.i('badad', C.c_uint16).value
    return level, 100 * n[1] / (n[0] * 5 / 6), 60 * n[2] / n[0], a.i('maxdma').value, a.i('overdma').value, bad, a.n


if __name__ == '__main__':
    levels = [int(x) for x in sys.argv[3:]] or range(1, 34)
    with multiprocessing.Pool() as p:
        r = p.map(measure, [(sys.argv[1], sys.argv[2], x) for x in levels], 1)
    for level, speed, fps, dma, over, bad, frames in r:
        print('level %2d  speed %5.1f%%  pictures/s %4.1f  max DMA %d (%d lines over)%s' % (
            level, speed, fps, dma, over, '  CRASH %x' % bad if bad or frames < 2000 else ''))
    print('worst speed %.1f%%  mean %.1f%%  mean pictures/s %.1f' % (
        min(x[1] for x in r), sum(x[1] for x in r) / len(r), sum(x[2] for x in r) / len(r)))
