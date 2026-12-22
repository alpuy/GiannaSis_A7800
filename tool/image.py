"""Inputs of the build. The front end (giana7800.py) sets these before importing build.py."""
c = None            # bytearray: unpacked 64 KB C64 image
pal = False         # True = PAL console
assemble = False    # True = rebuild the engine from ../src with ca65, False = use engine_*.json
