MCP={8:0,10:1,11:2,13:3,15:4,9:4}
HI={0:(0,3),1:(5,1),2:(1,3),3:(5,2),5:(3,3),6:(5,3),7:(6,2)}
PIPE=set(range(0x5d,0x6c))
def conv(ch,tab,cave,lv22):
    """returns converted glyphs(2048 bytes linear) + mask table"""
    out=bytearray(ch[:2048]);M=bytearray(256)
    for i in range(256):
        k=tab[i]&15;g=ch[i*8:i*8+8]
        if not any(g) and i!=0xf7: M[i]=255;continue
        if i<0x40 and k<8 and not 0x1c<=i<0x30: M[i]=1<<6;continue     # font: raw 1bpp
        if i==0xf7: M[i]=1<<5;continue
        if k>=8:
            px=[[(b>>s)&3 for s in(6,4,2,0)] for b in g]; p=MCP[k]
            if k==8 or k==0:
                if cave: px=[[0 if v==3 else v for v in r] for r in px]
                elif i in PIPE: px=[[2 if v==3 else v for v in r] for r in px]
            S={v for r in px for v in r}
            M[i]=(1<<p) if 3 in S else 0x1f
            if not S-{0}: M[i]=255
        else:
            p,v=HI[k]
            if k==0 and cave: v=0;
            if lv22 and i in PIPE: p,v=4,3
            px=[[ (v if (b>>s)&3 else 0) for s in(6,4,2,0)] for b in g]
            M[i]=1<<p
            if v==0:M[i]=255
        out[i*8:i*8+8]=bytes(r[0]<<6|r[1]<<4|r[2]<<2|r[3] for r in px)
    return out,M
