#!/usr/bin/env python3
"""Converts The Great Giana Sisters (Commodore 64) into an Atari 7800 cartridge image.

usage: giana7800.py GAME.(d64|zip|prg) [OUT.a78] [--pal] [--assemble] [--symbols FILE]

You need your own copy of the C64 disk: this repository contains no game code or graphics.
"""
import argparse
import hashlib
import json
import sys
import image
import unpack

# only the areas the conversion reads (the rest is scratch memory)
AREAS = [(0x0800, 0x4B00), (0x5000, 0xA000), (0xA080, 0xAC00), (0xC000, 0xC800), (0xD800, 0x10000)]
KNOWN = None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('game')
    p.add_argument('out', nargs='?')
    p.add_argument('--pal', action='store_true', help='build for PAL consoles (experimental)')
    p.add_argument('--assemble', action='store_true', help='rebuild the engine with ca65/ld65 (cc65)')
    p.add_argument('--symbols', help='write a JSON with engine labels and the C64->7800 address map')
    a = p.parse_args()
    print('Unpacking...')
    c = unpack.load(a.game)
    image.c, image.pal, image.assemble = bytearray(c) + bytearray(4), a.pal, a.assemble
    print('Converting...')
    try:
        import build
    except (AssertionError, KeyError, IndexError) as e:
        sys.exit('This does not look like the supported release of the game: %r' % (e,))
    out = a.out or 'giana_%s.a78' % ('pal' if a.pal else 'ntsc')
    open(out, 'wb').write(build.rom_file)
    if a.symbols:
        json.dump({'labels': build.lab, 'map': build.layout_map}, open(a.symbols, 'w'))
    print('%s written, sha1 %s' % (out, hashlib.sha1(build.rom_file).hexdigest()))


if __name__ == '__main__':
    main()
