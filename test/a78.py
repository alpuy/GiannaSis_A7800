"""Python driver of the small Atari 7800 emulator in a78.c (6502 + MARIA DMA + RIOT + SuperGame banks).

  gcc -O2 -shared -fPIC a78.c -o liba78.so
  python3 ../tool/giana7800.py GAME.zip giana.a78 --symbols giana.json
"""
import ctypes as C,json,os,shutil,tempfile
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE,'palntsc.py')).read())
class A78:
    def __init__(s,fn,symbols):
        f=tempfile.mktemp('.so');shutil.copy(os.path.join(HERE,'liba78.so'),f);s.l=C.CDLL(f);os.unlink(f)
        d=open(fn,'rb').read()[128:];r=(C.c_uint8*131072).in_dll(s.l,'rom');r[:]=d
        s.mem=(C.c_uint8*65536).in_dll(s.l,'mem');s.fb=(C.c_uint8*(263*160)).in_dll(s.l,'fbuf');s.inpt=(C.c_uint8*6).in_dll(s.l,'inpt');s.pokey=(C.c_uint8*16).in_dll(s.l,'pokey');s.ex=(C.c_uint8*65536).in_dll(s.l,'ex')
        j=json.load(open(symbols));s.lab=j['labels'];s.map=j['map']
        s.l.reset78();s.n=0
    def i(s,n,t=C.c_int):return t.in_dll(s.l,n)
    def where(s,p):  # 7800 address -> original C64 address or engine label
        for a,b,n in s.map:
            if a<=0xffff and n<=p<n+b-a: return 'c64:%04x'%(a+p-n)
        k=[(v,n) for n,v in s.lab.items() if 0x8000<=v<=p]
        return '%s+%d'%(max(k)[1],p-max(k)[0]) if k else '%04x'%p
    def rompoke(s,c64,v): # patch a byte of the relocated game code
        r=(C.c_uint8*131072).in_dll(s.l,'rom')
        p=[n+c64-a for a,b,n in s.map if a<=c64<b][0]
        r[(7*0x4000 if p>=0xc000 else 0)+(p&0x3fff)]=v
    def z(s,name): 
        a=s.lab[name];return s.mem[0x2000+a if a<256 else a]
    def g(s,a): # game var by C64 address
        return s.mem[0x2040+a if a<0x30 else a+0x1e00]
    def keys(s,k):
        v=0xff
        for c,b in dict(R=0x80,L=0x40,D=0x20,U=0x10).items():
            if c in k:v&=~b
        s.i('swcha',C.c_uint8).value=v;s.inpt[4]=0 if 'F' in k else 0x80;s.inpt[1]=0x80 if 'F' in k else 0;s.inpt[0]=0x80 if 'G' in k else 0
        s.i('swchb',C.c_uint8).value=0x0b&~(2 if 'S' in k else 0)&~(8 if 'P' in k else 0)
    def frame(s):
        s.l.frame78();s.n+=1
        if s.i('stopped').value: 
            rp=s.i('rp').value;r=(C.c_uint16*4096).in_dll(s.l,'ring');q=(C.c_uint8*4096).in_dll(s.l,'rsp')
            inv={v:k for k,v in s.lab.items()}
            print('STOP frame',s.n,'pc',hex(s.l.reg(0)),'bad',hex(s.i('badpc',C.c_uint16).value),hex(s.i('badad',C.c_uint16).value),'bank',s.i('bank',C.c_uint8).value)
            print(' '.join('%04x/%02x'%(r[(rp-i)&4095],q[(rp-i)&4095]) for i in range(60,0,-1)));return False
        return True
    def run(s,script,n,step=0,ims=None,cb=None):
        sc=dict((int(a.split(':')[0]),a.split(':')[1]) for a in script.split(',') if a)
        for k in range(n):
            if k in sc:s.keys(sc[k])
            if not s.frame():return False
            if cb:cb(s)
            if step and k%step==step-1:ims.append(s.shot())
        return True
    def shot(s):
        im=Image.frombytes('P',(160,263),bytes(s.fb));im.putpalette(NTSC);return im.crop((0,30,160,246)).resize((320,216)).convert('RGB')
def sheet(ims,fn,w=5):
    W=Image.new('RGB',(330*w,226*((len(ims)+w-1)//w)),(90,0,90))
    for i,x in enumerate(ims):W.paste(x,(i%w*330,i//w*226))
    W.save(fn)
