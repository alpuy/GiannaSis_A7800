"""D64 / PRG / ZIP -> the 64 KB memory image of the game, ready to run but not started."""
import io
import zipfile
from cpu6502 import CPU


def d64_files(d):
    """List of (name, bytes) for every PRG of a 35/40 track D64 image."""
    def off(t, s):
        spt = lambda t: 21 if t < 18 else 19 if t < 25 else 18 if t < 31 else 17
        return (sum(spt(i) for i in range(1, t)) + s) * 256
    out, t, s, seen = [], 18, 1, set()
    while t and (t, s) not in seen:
        seen.add((t, s))
        b = d[off(t, s):off(t, s) + 256]
        for i in range(0, 256, 32):
            e = b[i:i + 32]
            if e[2] & 7 != 2:
                continue
            f, ft, fs, sf = b'', e[3], e[4], set()
            while ft and (ft, fs) not in sf:
                sf.add((ft, fs))
                x = d[off(ft, fs):off(ft, fs) + 256]
                f += x[2:] if x[0] else x[2:x[1] + 1]
                ft, fs = x[0], x[1]
            out.append((e[5:21].rstrip(b'\xa0'), f))
        t, s = b[0], b[1]
    return out


def candidates(data):
    if data[:2] == b'PK':
        z = zipfile.ZipFile(io.BytesIO(data))
        for n in z.namelist():
            if n.lower().endswith(('.d64', '.prg')):
                yield from candidates(z.read(n))
    elif len(data) >= 174848:
        yield from (f for _, f in d64_files(data))
    else:
        yield data


def unpack(prg):
    ram = bytearray(65536 + 2)
    a = prg[0] | prg[1] << 8
    ram[a:a + len(prg) - 2] = prg[2:]
    ram[0], ram[1] = 0x2F, 0x37
    ram[0x314:0x316] = b'\x31\xea'
    cpu = CPU(ram, 0x080C)
    rom = lambda port: port & 7 == 7
    cpu.run({0x0C40: rom})      # layer 1 -> cracktro
    cpu.pc = 0x11A7             # ... as if SPACE had been pressed
    cpu.run({0x080B: rom})      # layer 2 -> second intro
    cpu.pc = 0x08E6             # ... skip it
    cpu.run({0xCA08: rom})      # layer 3 -> the game, with its menu about to start
    return bytes(ram[:65536])


def load(path):
    for prg in candidates(open(path, 'rb').read()):
        if len(prg) > 30000 and prg[:2] == b'\x01\x08':
            return unpack(prg)
    raise SystemExit('No main program (> 30 KB, loaded at $0801) found in ' + path)
