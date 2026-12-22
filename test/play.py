"""Runs a key script and saves a contact sheet.

usage: play.py giana.a78 giana.json "0:-,60:F,75:-,500:R" FRAMES STEP out.png
"""
import sys
from a78 import A78, sheet

a, ims = A78(sys.argv[1], sys.argv[2]), []
a.run(sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), ims)
sheet(ims, sys.argv[6])
print('max DMA', a.i('maxdma').value, 'busy cycles/frame', a.i('cycA').value // a.n)
