"""Builds the Atari 7800 cartridge from the unpacked C64 image (see image.py and giana7800.py)."""
import re,subprocess,sys,os,json,shutil,hashlib,tempfile
import reloc
from reloc import *
import gfxconv, conv
from dis import dis
import image
from cpu6502 import CPU
PAL=image.pal
HERE=os.path.dirname(os.path.abspath(__file__));SRC=os.path.join(HERE,'..','src')
PRE=os.path.join(HERE,'engine_%s.json'%('pal' if PAL else 'ntsc'))
FILL={}                           # label -> bytes: game derived tables placed into the engine image
c=reloc.c
# --------------------------------------------------- in-place edits of the C64 image (data only)
def text(s): return bytes((ord(x)-64 if x.isalpha() else ord(x) if x!=' ' else 0) for x in s)
t=text(' FIRE ONE PLAYER    SELECT TWO PLAYERS'); assert len(t)==c.index(0xff,0x154e)-0x154e,(len(t),c.index(0xff,0x154e)-0x154e)
c[0x154e:0x154e+len(t)]=t
t=text('  PRESS FIRE TO CONTINUE   ');c[0x36bc:0x36bc+27]=t
for a in range(0x36f7,0x37ff):       # $fd is an inverted dot in the original hi-score charset
    if c[a]==0xfd: c[a]=0
# ---------------------------------------------------- sprites
im=gfxconv.images();uniq,tab=gfxconv.chunks(im);REG=[0x9000,0xa000,0xb000,0xc000,0xd000,0xe000]
rom={b:bytearray(b'\xff'*0x4000) for b in range(8)}
def poke(bank,addr,data):
    if addr>=0xc000: bank=7;o=addr-0xc000
    else:o=addr-0x8000
    rom[bank][o:o+len(data)]=data
loc={}
for r in REG: poke(0,r,bytes(0x800))
for b,i in uniq.items():
    reg=REG[i//85];lo=(i%85)*3
    for ln in range(8): poke(0,reg+(7-ln)*256+lo,b[ln*3:ln*3+3])
    loc[i]=(lo,reg>>8)
# ---------------------------------------------------- layout of game bank
holes=[(0x8000,0x9000),(0x9800,0xa000),(0xa800,0xb000),(0xb800,0xc000),(0xc800,0xd000),(0xd800,0xe000),(0xe800,0xf000)]
extra={}
for k in range(3):
    extra['chlo%d'%k]=bytes(0 if v is None else loc[v][0] for v in tab[k])
    extra['chhi%d'%k]=bytes(0 if v is None else loc[v][1] for v in tab[k])
colt=bytes(c[0xab00:0xac00]);ch=bytes(c[0xc000:0xc800])
AN=[(0xa6,4),(0x46,6),(0xd0,3),(0xe7,3),(0x72,3),(0xec,6),(0xf7,1)]
for a in range(7):
    d=0x9d33+a*8;n=c[d+1]+1;ln=c[d+2]+1;p=c[d+6]|c[d+7]<<8;out=b''
    assert ln<=AN[a][1]*8+8,(a,ln)
    for f in range(n):
        src=c[p+2*f]|c[p+2*f+1]<<8;g=bytearray(2048);cc=AN[a][0]
        g[cc*8:cc*8+ln]=c[src:src+ln];g2,_=conv.conv(g,colt,False,False)
        if a==6: g2=g            # HUD icon: shown in 320A, raw bits
        out+=bytes(g2[cc*8:cc*8+ln])
    extra['AN_%d'%a]=out
extra['G_coltbl']=colt
def layout():
    hs=[list(h) for h in holes];sym={}
    for n,d in sorted(extra.items(),key=lambda t:-len(t[1])):
        for h in reversed(hs):
            if h[1]-h[0]>=len(d): sym[n]=h[0];poke(0,h[0],d);h[0]+=len(d);break
        else: raise Exception('no room '+n)
    return Layout(hs),sym
L,xs=layout()
# ---------------------------------------------------- symbols for the engine
src=''.join(open(os.path.join(SRC,f)).read() for f in('eng.s','sound.s','hiscore.s')) if os.path.isdir(SRC) else ''
g=[]
for s in sorted(set(re.findall(r'\bG_([0-9a-f]+)\b',src))):
    a=int(s,16);v=L(a) if a in code else data_map(a,L)
    if a==0x9f77 : v=L(a)
    g.append('G_%s=$%04x'%(s,v) if v>255 else 'G_%s=$%02x'%(s,v))
for s in sorted(set(re.findall(r'\bM_([0-9a-f]+)\b',src))): g.append('M_%s=$%04x'%(s,int(s,16)+0x4000))
g.append('L_9936=$b600')
for n,v in xs.items(): g.append('%s=$%04x'%(n,v))
for n in('JOYEN','PUNKV','JOYP','KEY1','KEYP','KEYS'): g.append('%s=$%04x'%(n,getattr(reloc,n)))
g.append('DIVN=%d'%(127 if PAL else 5));g.append('PALTV=%d'%PAL)
game_inc='\n'.join(g)+'\n'
# ---------------------------------------------------- charset variants etc
def level(n):                     # let the original unpacker expand level n
    m=bytearray(image.c[:65536])+bytearray(2);m[0]=0x2f;m[1]=0x35;m[0x20]=n;m[0x1f1]=0xff;m[0x1f2]=7
    CPU(m,0x9936).run({0x800:lambda p:True});return m[0xac00:0xc000]
lv={n:(level(n),0,(c[0x604e+n-1]&15,)) for n in range(1,40)}
for i,(cave,mono) in enumerate([(0,0),(1,0),(0,1),(1,1)]):
    o,M=conv.conv(ch,colt,cave,mono);src_f7=ch[0xf7*8:0xf7*8+8]
    o[0xfb*8:0xfb*8+8]=src_f7;M[0xfb]=255
    o[0xf7*8:0xf7*8+8]=bytes(sum((1 if (b>>s)&3 else 0)<<s for s in(6,4,2,0)) for b in src_f7)
    for e in(0xe7,0xe8,0xe9): M[e]=1
    d=bytes(o[(q)*8+7-p] for p in range(8) for q in range(256))+bytes(M)
    FILL['set%d'%i]=d
st=[];k3=[]
for l in range(0,41):
    if l in lv: cave=lv[l][2][0]==0
    else: cave=True
    if l==39: cave=True
    st.append((2 if l in(3,7,13,21) else 0)+(1 if cave else 0) if l!=22 else 3)
    k3.append(1 if l in lv and (l>33 or any((colt[q]&15)==11 for q in lv[l][0])) else 0)
FILL['k3tab']=bytes(k3);FILL['settab']=bytes(st)
def ramimg(base,n=256):
    o=bytearray(n)
    for a,b,t in VARS:
        for i in range(b-a):
            if base<=t+i<base+n:o[t+i-base]=c[a+i]
    return o
i26=ramimg(0x2600,512);i26[PUNKV-0x2600]=3;FILL['init26']=bytes(i26)
FILL['init1c']=bytes(ramimg(0x1c00));FILL['init1d']=bytes(ramimg(0x1d00))
# ---------------------------------------------------- colours
NT=[0x00,0x0f,0x33,0xa8,0x54,0xc5,0x82,0x1b,0x24,0xf2,0x36,0x04,0x07,0xda,0x87,0x0a]
PL=[0x00,0x0f,0x43,0xb8,0x64,0xd5,0x92,0x2b,0x34,0x22,0x46,0x04,0x07,0xea,0x97,0x0a]
colors_inc=('.byte '+','.join('$%02x'%v for v in (PL if PAL else NT))+'\n')
f0=17734475/10/2/ (1 if PAL else 1); clk=1773447.0 if PAL else 1789772.5
SF=985248/16777216
rec=[round(clk/(2*SF*(m*256+128))) for m in range(128,256)]
rs=[min(65535,round(clk/28/(2*SF*(m*256+128))*1024)) for m in range(128,256)]
att=[2,8,16,24,38,56,68,80,100,250,500,800,1000,3000,5000,8000]
at=[min(65280,round(65280*20/t)) for t in att];dr=[min(65280,round(65280*20/(3*t)*1.6)) for t in att]
def bt(n,v): return n+': .byte '+','.join(str(x) for x in v)+'\n'
sndtab_inc=(bt('recl',[r&255 for r in rec])+bt('rech',[r>>8 for r in rec])+bt('rsl',[r&255 for r in rs])+bt('rsh',[r>>8 for r in rs])
 +bt('atkl',[r&255 for r in at])+bt('atkh',[r>>8 for r in at])+bt('drl',[r&255 for r in dr])+bt('drh',[r>>8 for r in dr]))
link_cfg=('''MEMORY { ZP: start=$70,size=$90; MB: start=$a000,size=$2000,fill=yes,fillval=$ff,file="mb.bin"; CB: start=$8000,size=$4000,fill=yes,fillval=$ff,file="cb.bin";
 G0: start=$%04x,size=$%x,file="g0.bin"; RM: start=$7b00,size=$500; EN: start=$f000,size=$ff8,fill=yes,fillval=$ff,file="en.bin"; VE: start=$fff8,size=8,file="ve.bin"; }
SEGMENTS { ZEROPAGE: load=ZP,type=zp,optional=yes; ENG: load=EN,type=ro; G0: load=G0,type=ro; VEC: load=VE,type=ro; CBANK: load=CB,type=ro,align=256; RCODE: load=CB,run=RM,type=rw,define=yes; MBANK: load=MB,type=ro; }
'''%max(((a,b-a) for a,b in L.free if a<0xc000),key=lambda t:t[1]))
sig=hashlib.sha1((game_inc+colors_inc+sndtab_inc+src).encode()).hexdigest() if src else None
def assemble():
    old=os.getcwd();d=tempfile.mkdtemp();os.chdir(d)
    try:
        for n,t in(('game.inc',game_inc),('colors.inc',colors_inc),('sndtab.inc',sndtab_inc),('link.cfg',link_cfg)): open(n,'w').write(t)
        for f in('eng.s','sound.s','hiscore.s'): shutil.copy(os.path.join(SRC,f),d)
        for a in(['ca65','-g','eng.s','-o','eng.o'],['ld65','-C','link.cfg','eng.o','-Ln','eng.lab','-m','eng.map']):
            r=subprocess.run(a,capture_output=True,text=True)
            if r.returncode: sys.exit(r.stdout+r.stderr)
        lab={}
        for l in open('eng.lab'):
            p=l.split()
            if not re.match(r'\.(@|L[0-9A-F]{4}$)',p[2]): lab[p[2][1:]]=int(p[1],16)
        return {'labels':lab,'bin':{n:open(n+'.bin','rb').read().hex() for n in('en','ve','g0','mb','cb')}}
    finally: os.chdir(old);shutil.rmtree(d)
if image.assemble: E=assemble();E['sig']=sig;json.dump(E,open(PRE,'w'),indent=0,sort_keys=True)
else:
    E=json.load(open(PRE))
    if sig and E['sig']!=sig: sys.exit('engine_*.json does not match the sources: run again with --assemble')
lab=E['labels'];B={n:bytearray(bytes.fromhex(v)) for n,v in E['bin'].items()}
for n,d in FILL.items():
    o=lab[n]-0x8000;assert not any(B['cb'][o:o+len(d)]),n
    B['cb'][o:o+len(d)]=d
poke(7,0xf000,B['en']);poke(7,0xfff8,B['ve'])
g0=max(((a,b-a) for a,b in L.free if a<0xc000),key=lambda t:t[1])[0];poke(0,g0,B['g0'])
poke(3,0x8000,B['cb'])
# ---------------------------------------------------- relocate code
HOOK={0x9f77:'joy',0x41c0:None,0x41c3:'f_41c3',0x41c6:'f_41c6',0x41c9:'f_41c9',0x9881:'print',0x98d9:'pbcd',0x9f45:'clear',0x9936:'load',0x1fb0:'swapr',0x1d14:'markd',0x325d:'hiscore'}
STORE={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
REALCODE=set()
overl=set()
for a,n in code.items():
    for i in range(1,n[2]):
        if a+i in code: overl.add(a)
def fix(a,n,cm,dm,out,base):
    nm,m,l,v,t=n
    if a in overl: return
    o=a-base
    if nm in('JSR','JMP') and m=='abs':
        w=cm(v,a)
    elif m in('abs','abx','aby'):
        w=dm(v)
        if nm in STORE and not (m=='abs' and nm in('LDA',)) and 0x8000<=w<0xc000: raise Exception('store to ROM %x %s -> %x'%(a,t,w))
    elif m in('zp','zpx','zpy','izx','izy'):
        w=dm(v);assert w<256;out[o+1]=w;return
    else:return
    if w is None: raise Exception('unmapped %x %s'%(a,t))
    out[o+1]=w&255;out[o+2]=w>>8
def cmG(v,a):
    if v in HOOK: return lab[HOOK[v]]
    return L(v)
PTRP=[];ERR=[]
def ptrs(cd,dm,out):
    ks=sorted(cd)
    for a in ks:
        if a in PATCHED and out is img: continue
        n=cd[a]
        if n[0]=='LDA' and n[1]=='imm':
            b=a+2;d=a+4;e=a+6
            if all(x in cd for x in(b,d,e)) and cd[b][0]=='STA' and cd[b][1]=='zp' and cd[d][0]=='LDA' and cd[d][1]=='imm' and cd[e][0]=='STA' and cd[e][1]=='zp' and cd[e][3]==cd[b][3]+1 and cd[b][3] in(2,4,6):
                v=n[3]|cd[d][3]<<8
                if v==0: continue
                w=dm(v);PTRP.append((hex(a),hex(v),hex(w)));out[a+1]=w&255;out[d+1]=w>>8
img=bytearray(c)
def P(a,h): img[a:a+len(bytes.fromhex(h))]=bytes.fromhex(h)
PATCHED=set()
def J(a,op,target,n=3):
    w=lab[target] if isinstance(target,str) else L(target)
    img[a]=op;img[a+1]=w&255;img[a+2]=w>>8
    for i in range(3,n): img[a+i]=0xea
    PATCHED.update(range(a,a+max(3,n)))
def NOP(a,n):
    for i in range(n): img[a+i]=0xea
    PATCHED.update(range(a,a+n))
J(0xd28,0x4c,'draw')
J(0x1003,0x4c,'rotq')              # clouds and title text: the rotation waits for the buffer flip
J(0x146d,0x20,'punk');J(0x1470,0x4c,0x149d);PATCHED.update(range(0x1470,0x1478))
NOP(0x81b,2);NOP(0x81d,3)
NOP(0x855,3)                      # keep RAM already cleared
J(0x2858,0x20,'coll');J(0x2861,0x4c,0x286b)
NOP(0x21a3,3);NOP(0x21b9,3);NOP(0x870,3)
J(0x1bc1+3+2,0x20,'blkcol',4) if False else None
NOP(0x32df,3);NOP(0x32f6,3)
img[0x33e7+3]=0x60 if img[0x33e7+3]!=0x60 else 0x60
NOP(0x9f81,3);NOP(0x9f7f,2)
for a,n in code.items():          # keyboard column selects would overwrite the copy of the joystick
    if n[0]=='STA' and n[3]==0xdc00 and a not in PATCHED: NOP(a,3)
T1=[a for a in code if 0x90e<=a<0x933 and code[a][0]=='LDA' and code[a][3]==0xdc01][0]
for a,k in((T1,'KEY1'),(0x805,'KEYS'),(0x218e,'KEYP'),(0x2197+0,'KEYS'),(0x219a,'KEYS'),(0x21a6,'KEYS')):
    if a in code and code[a][0]=='LDA' and code[a][3]==0xdc01:
        w=getattr(reloc,k);img[a+1]=w&255;img[a+2]=w>>8;PATCHED.update(range(a,a+3))
J(0x91b,0xea,'joy') if False else None
# block colour test at 1bc4: ldy #0 / lda (10),y / and #0f
i=0x1bc4;assert img[i:i+6]==bytes.fromhex('a000b110290f'),img[i:i+6].hex()
J(i,0x20,'blkcol',6)
gc={a:n for a,n in code.items() if any(x<=a<y for x,y in PIECES)}
dmG=lambda v:data_map(v,L)
for a,n in sorted(gc.items()):
    if a in PATCHED: continue
    try: fix(a,n,cmG,dmG,img,0)
    except Exception as e: ERR.append(str(e)+' at %x'%a)
if ERR: print('ERRORS',ERR);sys.exit(1)
ptrs(gc,dmG,img)
# screen base additions: adc #$00 / adc #$c8 -> adc SCR / adc SCR+1
for a in range(0x800,0xa000):
    if c[a]==0x69 and c[a+1]==0xc8 and a in gc:
        b=max(x for x in gc if x<a-5 and gc[x][0]=='ADC');assert c[b+1]==0,(hex(a),hex(b))
        img[b]=0x65;img[b+1]=lab['SCR'];img[a]=0x65;img[a+1]=lab['SCR']+1
P(0x1f3f,'6970')
# pointer tables
def W(a,v): img[a]=v&255;img[a+1]=v>>8
for i in range(5): W(0x9bd2+2*i,L(c[0x9bd2+2*i]|c[0x9bd3+2*i]<<8))
for i in range(24): W(0x3009+2*i,L(c[0x3009+2*i]|c[0x300a+2*i]<<8))
for i in range(40):
    v=c[0x3d20+2*i]|c[0x3d21+2*i]<<8
    if L(v) is not None and 0x3d20<v<0x41c0: W(0x3d20+2*i,L(v))
for i in(20,21,22,23):
    r=c[0x3009+2*i]|c[0x300a+2*i]<<8;v=c[r+14]|c[r+15]<<8
    if v: W(r+14,L(v))
for a,b,n in L.map: poke(0,n,img[a:b])
# ---------------------------------------------------- bank 1: level data and unpacker
lb=bytearray(0x4000);lb[0:0x3600]=c[0x6000:0x9600]
for i in range(39):
    v=c[0x6000+2*i]|c[0x6001+2*i]<<8;v+=0x2000;lb[2*i]=v&255;lb[2*i+1]=v>>8&255
first=min(c[0x9200+2*i]|c[0x9201+2*i]<<8 for i in range(1,20));n=(first-0x9200)//2
for i in range(n):
    v=c[0x9200+2*i]|c[0x9201+2*i]<<8;v+=0x2000;o=0x3200+2*i;lb[o]=v&255;lb[o+1]=v>>8&255
off=0xb600-0x9936
def cmL(v,a): assert 0x9936<=v<0x9a4f,hex(v);return v+off
def dmL(v):
    if 0x6000<=v<0x9600:return v+0x2000
    return data_map(v,L)
seg=bytearray(65536);seg[:65536]=c[:65536];lc={a:n for a,n in code.items() if 0x9936<=a<0x9a4f}
for a,n in lc.items(): fix(a,n,cmL,dmL,seg,0)
PTRP.clear();ptrs(lc,dmL,seg)
for a,n in lc.items():
    if n[0]=='CMP' and n[1]=='imm' and n[3]==0xc0: seg[a+1]=0x54
lb[0x3600:0x3600+0x9a4f-0x9936]=seg[0x9936:0x9a4f];rom[1][:]=lb
# ---------------------------------------------------- bank 2: music player + data
seg=bytearray(65536);seg[:65536]=c[:65536]
mc_={a:n for a,n in code.items() if 0x41c0<=a<0x4a7a}
def cmM(v,a): return v+0x4000 if 0x41c0<=v<0x4a80 else 0xc000
def dmM(v):
    for a,b,n in VARS:
        if a<=v<b:return n+v-a
    if 0x41c0<=v<0x6000:return v+0x4000
    if v>=0xac00 and v<0xb000: return 0xc000
    return data_map(v,L)
for a,n in mc_.items(): fix(a,n,cmM,dmM,seg,0)
for a in list(range(0x41cc,0x41e4,2))+list(range(0x5a7e,0x5b40,2))+list(range(0x5e67,0x5ecb,2))+list(range(0x5f91,0x5fbd,2)):
    v=c[a]|c[a+1]<<8
    if 0x41c0<=v<0x6000: seg[a+1]=(v>>8)+0x40
rom[2][0x1c0:0x2000]=seg[0x41c0:0x6000];rom[2][0x2000:0x4000]=B['mb']
# ---------------------------------------------------- output
data=b''.join(bytes(rom[i]) for i in range(8));assert len(data)==131072
h=bytearray(128);h[0]=3;h[1:17]=b'ATARI7800\0\0\0\0\0\0\0'
t=b'Giana Sisters (C64 conversion)';h[17:17+len(t)]=t
h[49:53]=len(data).to_bytes(4,'big');h[53]=0;h[54]=0x02|0x04|0x40;h[55]=1;h[56]=1;h[57]=1 if PAL else 0;h[58]=0
h[100:128]=b'ACTUAL CART DATA STARTS HERE'
rom_file=bytes(h)+data;layout_map=L.map
