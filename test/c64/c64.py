import ctypes as C, sys, os
# C64 emulator used for the analysis. Needs the free "open-roms" binaries (github.com/MEGA65/open-roms):
#   OPENROMS=/path/to/open-roms/bin ; gcc -O2 -shared -fPIC -I.. c64emu.c -o libc64.so
HERE=os.path.dirname(os.path.abspath(__file__))
PAL=[(0,0,0),(255,255,255),(136,57,50),(103,182,189),(139,63,150),(85,160,73),(64,49,141),(191,206,114),(139,84,41),(87,66,0),(184,105,98),(80,80,80),(120,120,120),(148,224,137),(120,105,196),(159,159,159)]
class M:
    def __init__(s):
        import shutil,tempfile
        f=tempfile.mktemp('.so');shutil.copy(os.path.join(HERE,'libc64.so'),f);s.l=C.CDLL(f);os.unlink(f)
        g=lambda n,k:(C.c_uint8*k).in_dll(s.l,n)
        for n,k in dict(ram=65536,krom=8192,brom=8192,crom=4096,col=1024,vic=64,sid=32,cia1=16,cia2=16,ex=65536,rdm=65536,wrm=65536,fb=312*384,keys=8,iolog=65536).items(): setattr(s,n,g(n,k))
        R=os.environ['OPENROMS']+'/'
        d=open(R+'kernal_generic.rom','rb').read();s.krom[:]=d[-8192:]
        d=open(R+'basic_generic.rom','rb').read();s.brom[:]=d[:8192]
        d=open(R+'chargen_openroms.rom','rb').read();s.crom[:]=d[:4096]
        s.l.reset(); s.frame=0;s.files={}
    def v(s,n,t=C.c_int): return t.in_dll(s.l,n)
    def frames(s,n,cb=None):
        for _ in range(n):
            left=312
            while 1:
                left=s.l.runlines(312 if left==0 else left)
                st=s.v('stop').value
                if st==1:
                    nm=(C.c_char*64).in_dll(s.l,'loadname').raw[:s.v('loadlen').value]
                    print('LOAD/SAVE',s.frame,hex(C.c_uint16.in_dll(s.l,'loadpc').value),nm,'x/y',s.l.getreg(2),s.l.getreg(3),'sa',s.v('loadsa').value)
                    f=s.files.get(nm)
                    if f:
                        a=f[0]+256*f[1] if s.v('loadsa').value else s.l.getreg(2)+256*s.l.getreg(3)
                        for i,b in enumerate(f[2:]): s.ram[(a+i)&65535]=b
                        e=a+len(f)-2
                        s.ram[0xae]=e&255;s.ram[0xaf]=e>>8&255
                        s.l.loadret(1,e&255,e>>8&255)
                    else: s.l.loadret(0,0,0)
                    continue
                if s.l.getreg(7): print('JAM',hex(s.l.getreg(0)));return False
                break
            s.frame+=1
            if cb: cb(s)
        return True
    def shot(s,fn,k=1):
        from PIL import Image
        im=Image.frombytes('P',(384,312),bytes(s.fb));im.putpalette([c for p in PAL for c in p]);im=im.crop((16,35,368,267))
        if k!=1: im=im.resize((im.width*k,im.height*k))
        if fn: im.convert('RGB').save(fn)
        return im.convert('RGB')
    def key(s,r,c,on=1): s.keys[r]=(s.keys[r]|1<<c) if on else s.keys[r]&~(1<<c)
    def run(s,f):
        a=f[0]+256*f[1]
        for i,b in enumerate(f[2:]): s.ram[a+i]=b
