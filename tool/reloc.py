# Relocates the original 6502 code/data into Atari 7800 banks.
from trace import trace
from dis import dis
from image import c
SH=0x1b00; SID=0x1b40; DUM=0x1b30
ENTRY=[0x325d,0x3348,0x33c6,0x34cc,0x2f3c]
code,tgt=trace(ENTRY)
# ---- RAM variable areas embedded in code
VARS=[];
def addv(lst,base):
    for a,b in lst: VARS.append((a,b,base)); base+=b-a
    return base
e1=addv([(0x14f5,0x14f7),(0x151a,0x151c),(0x1536,0x154e),(0x200e,0x200f),(0x2137,0x2162),(0x31ef,0x31f2),(0x3202,0x3207),(0x3211,0x322a),(0x9b02,0x9ba0),(0x9d32,0x9d33),(0x4ac2,0x4acb)],0x2600)
assert e1<=0x2798,hex(e1)
e2=addv([(0x36f7,0x37ff)],0x1c00)
e3=addv([(0x41e4,0x4287)],0x1d10)
JOYEN=0x27a0;PUNKV=0x27a1;ZERO=0x27a2;JOYP=0x27a3;KEY1=0x27a4;KEYP=0x27a5;KEYS=0x27a6
# ---- ROM pieces for game bank (c64 ranges)
PIECES=[(0x81b,0xd2b),(0xdaf,0x1217),(0x13be,0x1477),(0x149d,0x14f5),(0x14f7,0x151a),(0x151d,0x1536),(0x154e,0x160a),(0x1675,0x1fb0),
 (0x200f,0x2137),(0x2162,0x2768),(0x277d,0x2f2a),(0x2f2a,0x2f52),(0x2f52,0x2fe8),(0x2fe8,0x3000),(0x3000,0x31ef),(0x31f2,0x3202),(0x3207,0x3211),
 (0x32df,0x3348),(0x33c6,0x33eb),(0x3450,0x3459),(0x345f,0x3566),(0x3688,0x36f7),
 (0x3d20,0x41c0),(0x604e,0x6170),(0x93c8,0x93e0),(0x991d,0x9936),(0x9a4f,0x9a56),(0x9a56,0x9b02),(0x9ba0,0x9bd2),(0x9bd2,0x9c20),(0x9c20,0x9d20),(0x9d20,0x9d32),(0x9d33,0x9d6b),(0x9dc5,0x9de9),
 (0x9de9,0x9f45),(0x9f77,0x9fae),(0x9fae,0x9fd3)]
for _a,_n in code.items():
    for _x,_y in PIECES:
        assert _a in(0x33ea,0xd2a) or not (_x<=_a<_y<_a+_n[2]),'piece %x-%x cuts the instruction at %x'%(_x,_y,_a)
class Err(Exception):pass
def build_atoms():
    atoms=[]
    for a,e in PIECES:
        cur=a;x=a
        while x<e:
            if x in code:
                n=code[x];nx=x+n[2]
                if n[0] in('RTS','JMP','RTI') : atoms.append([cur,nx]);cur=nx
                x=nx
            else:
                y=x
                while y<e and y not in code:y+=1
                if x>cur: atoms.append([cur,x])
                atoms.append([x,y]);cur=y;x=y
        if cur<e:atoms.append([cur,e])
    # merge atoms linked by relative branches
    def idx(v):
        for i,(a,b) in enumerate(atoms):
            if a<=v<b:return i
    ch=True
    while ch:
        ch=False
        for a,n in code.items():
            if n[1]=='rel':
                i=idx(a);j=idx(n[3])
                if i is None: continue
                assert j is not None,(hex(a),n[4])
                if i!=j:
                    i,j=min(i,j),max(i,j)
                    for k in range(i,j): assert atoms[k][1]==atoms[k+1][0],(hex(a),n[4],[hex(z) for z in atoms[k]+atoms[k+1]])
                    atoms[i][1]=atoms[j][1];del atoms[i+1:j+1];ch=True;break
    return atoms
ATOMS=build_atoms()
class Layout:
    def __init__(s,holes):
        s.map=[];s.holes=[list(h) for h in holes]
        # best fit decreasing on groups of consecutive atoms: simple first-fit in order
        todo=sorted(ATOMS,key=lambda t:-(t[1]-t[0]))
        for a,b in todo:
            for h in sorted(s.holes,key=lambda h:h[1]-h[0]):
                if h[1]-h[0]>=b-a: s.map.append((a,b,h[0]));h[0]+=b-a;break
            else: raise Err('no room %x-%x free %s'%(a,b,s.holes))
        s.free=[(h[0],h[1]) for h in s.holes]
    def __call__(s,v):
        for a,b,n in s.map:
            if a<=v<b:return n+v-a
        return None
def data_map(v,L):
    if v==0x9f77: return JOYEN
    if v==0xcc03: return PUNKV
    if v==0xc000: return ZERO
    for a,b,n in VARS:
        if a<=v<b:return n+v-a
    if v<0x30: return v+0x40
    if 0x9a<=v<0x100: return v
    if v in(0xa9,0x18a9,0xffa9,0x1a9,0x80a9,0x27a9,0x21a9): return v
    if 0x400<=v<0x800: return v+0x1e00
    if 0xc800<=v<0xcc00: return v-0xc800+0x5c00
    if 0xac00<=v<0xc000: return v-0xac00+0x4000
    if 0xd000<=v<0xd030: return SH+v-0xd000
    if 0xd400<=v<0xd419: return SID+v-0xd400
    if 0xd800<=v<0xdc00: return v
    if v==0xd7ff: return v
    if v==0xc7ff: return 0x5bff
    if 0xdc00<=v<0xde00: return JOYP if v==0xdc00 else DUM
    if 0xfffa<=v<=0xffff: return v
    if 0xab00<=v<0xac00: return 0xc000
    r=L(v)
    if r is not None:return r
    # base addresses just before a table (indexed -1)
    r=L(v+1)
    if r is not None:return r-1
    raise Err('data_map %x'%v)
