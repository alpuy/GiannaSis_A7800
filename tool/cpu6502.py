"""Tiny 6502 interpreter, just enough to let the original (crunched) C64 program unpack itself.

There is no VIC, CIA or KERNAL: reads from the I/O area return a changing value, and any call
into ROM returns immediately. Only official opcodes are implemented.
"""


class CPU:
    def __init__(s, ram, pc, sp=0xF0):
        s.ram, s.pc, s.sp = ram, pc, sp
        s.a = s.x = s.y = 0
        s.p = 4

    def run(s, stop, limit=40_000_000):
        """Run until stop(pc) is hit. `stop` maps a pc to a predicate on the $01 port value."""
        m = s.ram
        a, x, y, sp, pc = s.a, s.x, s.y, s.sp, s.pc
        c = s.p & 1
        d = (s.p >> 3) & 1
        nz = 1              # last result: Z = (nz & 255 == 0), N = nz & 0x180
        v = (s.p >> 6) & 1
        tick = 0
        for _ in range(limit):
            if pc in stop and stop[pc](m[1]):
                break
            if pc >= 0xE000 and m[1] & 2:           # KERNAL ROM: return at once
                pc = (m[0x100 + ((sp + 1) & 255)] | m[0x100 + ((sp + 2) & 255)] << 8) + 1 & 0xFFFF
                sp = (sp + 2) & 255
                continue
            op = m[pc]
            lo = op & 0x1F
            # ---- branches
            if lo == 0x10:
                g = op >> 6
                if g == 3:
                    t = (nz & 255) == 0
                elif g == 2:
                    t = c
                elif g == 0:
                    t = nz & 0x180
                else:
                    t = v
                if bool(t) == bool(op & 0x20):
                    o = m[pc + 1]
                    pc = (pc + 2 + (o - 256 if o > 127 else o)) & 0xFFFF
                else:
                    pc += 2
                continue
            # ---- implied
            if lo in (0x08, 0x18) or op in (0x0A, 0x2A, 0x4A, 0x6A, 0x8A, 0xAA, 0xCA, 0xEA, 0x9A, 0xBA):
                pc += 1
                if op == 0xC8: y = nz = (y + 1) & 255
                elif op == 0x88: y = nz = (y - 1) & 255
                elif op == 0xE8: x = nz = (x + 1) & 255
                elif op == 0xCA: x = nz = (x - 1) & 255
                elif op == 0x18: c = 0
                elif op == 0x38: c = 1
                elif op == 0x0A: c = a >> 7; a = nz = (a << 1) & 255
                elif op == 0x4A: c = a & 1; a = nz = a >> 1
                elif op == 0x2A: t = a << 1 | c; c = t >> 8; a = nz = t & 255
                elif op == 0x6A: t = a | c << 8; c = a & 1; a = nz = t >> 1
                elif op == 0xAA: x = nz = a
                elif op == 0xA8: y = nz = a
                elif op == 0x8A: a = nz = x
                elif op == 0x98: a = nz = y
                elif op == 0x9A: sp = x
                elif op == 0xBA: x = nz = sp
                elif op == 0x48: m[0x100 + sp] = a; sp = (sp - 1) & 255
                elif op == 0x68: sp = (sp + 1) & 255; a = nz = m[0x100 + sp]
                elif op == 0x08:
                    m[0x100 + sp] = c | ((nz & 255) == 0) << 1 | d << 3 | 0x30 | v << 6 | (nz & 0x180 != 0) << 7
                    sp = (sp - 1) & 255
                elif op == 0x28:
                    sp = (sp + 1) & 255; t = m[0x100 + sp]
                    c = t & 1; d = t >> 3 & 1; v = t >> 6 & 1
                    nz = 0 if t & 2 else (0x80 if t & 0x80 else 1)
                elif op == 0xD8: d = 0
                elif op == 0xF8: d = 1
                elif op == 0xB8: v = 0
                elif op in (0x58, 0x78, 0xEA): pass
                else: raise RuntimeError('opcode %02x at %04x' % (op, pc - 1))
                continue
            # ---- jumps
            if op == 0x4C: pc = m[pc + 1] | m[pc + 2] << 8; continue
            if op == 0x20:
                t = pc + 2
                m[0x100 + sp] = t >> 8; m[0x100 + (sp - 1 & 255)] = t & 255
                sp = (sp - 2) & 255
                pc = m[pc + 1] | m[pc + 2] << 8; continue
            if op == 0x60:
                pc = (m[0x100 + ((sp + 1) & 255)] | m[0x100 + ((sp + 2) & 255)] << 8) + 1 & 0xFFFF
                sp = (sp + 2) & 255; continue
            if op == 0x6C:
                t = m[pc + 1] | m[pc + 2] << 8; pc = m[t] | m[(t & 0xFF00) | (t + 1 & 255)] << 8; continue
            # ---- effective address
            if lo in (5, 4, 6): e = m[pc + 1]; pc += 2
            elif lo == 0x11: t = m[pc + 1]; e = (m[t] | m[t + 1 & 255] << 8) + y & 0xFFFF; pc += 2
            elif lo in (0, 2, 9): e = pc + 1; pc += 2
            elif lo in (0xD, 0xC, 0xE): e = m[pc + 1] | m[pc + 2] << 8; pc += 3
            elif lo == 0x19: e = (m[pc + 1] | m[pc + 2] << 8) + y & 0xFFFF; pc += 3
            elif lo in (0x1D, 0x1C): e = (m[pc + 1] | m[pc + 2] << 8) + x & 0xFFFF; pc += 3
            elif lo == 0x1E: e = (m[pc + 1] | m[pc + 2] << 8) + (y if op == 0xBE else x) & 0xFFFF; pc += 3
            elif lo in (0x15, 0x14): e = m[pc + 1] + x & 255; pc += 2
            elif lo == 0x16: e = m[pc + 1] + (y if op in (0x96, 0xB6) else x) & 255; pc += 2
            elif lo == 1: t = m[pc + 1] + x; e = m[t & 255] | m[t + 1 & 255] << 8; pc += 2
            else: raise RuntimeError('opcode %02x at %04x' % (op, pc))
            io = 0xD000 <= e < 0xE000 and m[1] & 4 and m[1] & 3
            g, o = op & 3, op >> 5
            # ---- stores
            if o == 4:
                if not io: m[e] = a if g == 1 else x if g == 2 else y
                continue
            if io: tick += 1; w = tick & 255
            else: w = m[e]
            if g == 1:
                if o == 5: a = nz = w
                elif o == 0: a = nz = a | w
                elif o == 1: a = nz = a & w
                elif o == 2: a = nz = a ^ w
                elif o == 6: t = a - w; c = t >= 0; nz = t & 255; c = int(c)
                else:
                    if d: raise RuntimeError('decimal mode at %04x' % pc)
                    if o == 7: w ^= 255
                    t = a + w + c
                    v = ((~(a ^ w) & (a ^ t)) >> 7) & 1
                    c = t >> 8; a = nz = t & 255
                continue
            if g == 2:
                if o == 5: x = nz = w; continue
                if o == 6: w = nz = (w - 1) & 255
                elif o == 7: w = nz = (w + 1) & 255
                elif o == 0: c = w >> 7; w = nz = (w << 1) & 255
                elif o == 1: t = w << 1 | c; c = t >> 8; w = nz = t & 255
                elif o == 2: c = w & 1; w = nz = w >> 1
                else: t = w | c << 8; c = w & 1; w = nz = t >> 1
                if not io: m[e] = w
                continue
            if o == 5: y = nz = w
            elif o == 6: t = y - w; c = int(t >= 0); nz = t & 255
            elif o == 7: t = x - w; c = int(t >= 0); nz = t & 255
            elif o == 1:
                v = w >> 6 & 1
                nz = (w & a) | (w & 0x80) << 1
            else: raise RuntimeError('opcode %02x at %04x' % (op, pc))
        else:
            raise RuntimeError('unpacking did not finish (pc=%04x)' % pc)
        s.a, s.x, s.y, s.sp, s.pc = a, x, y, sp, pc
