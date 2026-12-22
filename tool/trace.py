import sys
from image import c as r
from entries import ENTRIES
from dis import dis
def ingame(a): return 0x800<=a<0x4a80 or 0x9600<=a<0xa000
def trace(extra=()):
    code={};q=list(ENTRIES)+list(extra);tgt={}
    while q:
        a=q.pop()
        while ingame(a) and a not in code:
            n,m,l,v,t=dis(r,a)
            if n in('JAM',):print('bad',hex(a));break
            code[a]=(n,m,l,v,t)
            if m=='rel' or n in('JSR',) or (n=='JMP' and m=='abs'):
                tgt.setdefault(v,[]).append(a);q.append(v)
            if n in('RTS','RTI','BRK') or n=='JMP':break
            a+=l
    return code,tgt
