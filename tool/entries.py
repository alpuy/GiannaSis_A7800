"""Code entry points that static tracing cannot find alone (jump tables, IRQ handlers, SMC targets).
Obtained from the execution coverage of a C64 emulator, see docs/02."""
ENTRIES = [
    0x081b, 0x1271, 0x12f4, 0x1361, 0x3590,
]
