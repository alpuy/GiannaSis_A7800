from image import c
HIRES=set([0xc2,0xc4,0xc5,0xc6,0xc7,0xc8,0xc9,0xdf,0xe0,0xe1,0xe2]+list(range(0xf7,0xfd)))
def raw(p,punk=0):
    a=0xa080+(p-0x30)*64 if punk and p<0x58 else 0xc000+p*64
    return c[a:a+63]
def px(d,hi):
    r=[]
    for y in range(21):
        w=d[y*3]<<16|d[y*3+1]<<8|d[y*3+2]
        r.append([(w>>(22-2*x))&3 for x in range(12)])
    if hi: r=[[2 if v else 0 for v in l] for l in r]
    return r
def pad(r,n=24): return r+[[0]*12 for _ in range(n-len(r))]
def giana(p,punk):
    s=[px(raw(p+i,punk),i==2 or p==0x5d) for i in range(3)]
    A=[[0]*12 for _ in range(24)];B=[[0]*12 for _ in range(24)]
    # sprite0 on top, then 1 (y+1), then 2 (y+2)
    for i in(2,1,0):
        for y in range(21):
            for x in range(12):
                v=s[i][y][x]
                if not v: continue
                A[y+i][x]=B[y+i][x]=0
                if i==2: B[y+i][x]=1          # white
                elif i==1 and v==2: B[y+i][x]=3  # blue dress
                else: A[y+i][x]=v
    return A,B
def images():
    im={}
    for p in range(0x60,0x100): im[p]=pad(px(raw(p),p in HIRES))
    for p in range(0x30,0x60,3):
        A,B=giana(p,0);A2,B2=giana(p,1)
        im[p]=A;im[p+1]=B;im[p+2]=A2;im[p-0x30]=B2
    return im
def chunks(im,cap=510):
    uniq={};tab=[[None]*256 for _ in range(3)]
    for i,r in sorted(im.items()):
        for k in range(3):
            b=bytes(sum(v<<(6-2*j) for j,v in enumerate(l[q*4:q*4+4])) for l in r[k*8:k*8+8] for q in range(3))
            if any(b): tab[k][i]=uniq.setdefault(b,len(uniq))
    return uniq,tab
