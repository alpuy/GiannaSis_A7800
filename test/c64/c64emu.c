#include <stdint.h>
#include <string.h>
#include <stdio.h>
uint8_t ram[65536],krom[8192],brom[8192],crom[4096],col[1024],vic[64],sid[32],cia1[16],cia2[16];
uint8_t ex[65536],rdm[65536],wrm[65536]; // coverage: ex 1=opcode
uint8_t fb[312*384];int prof[4];int depth; uint8_t joy2=0xff,joy1=0xff,keys[8]; 
typedef struct{uint32_t c;uint8_t r,v;}SW; SW sidlog[2000000];int nsid; uint32_t totcyc;
int trapload=1; uint16_t loadpc; char loadname[64];int loadlen,loadsa; int stop; uint16_t bp[16];int nbp;
static int line; static int ta[2],tb[2]; static uint8_t icr1,imask1,irqf; static int spcol,bgcol;
uint16_t vwr_pc[64]; uint16_t iolog_pc[4096]; uint8_t iolog[65536]; // pcs that touch IO
static uint16_t opc; int lastkey;
static int io(void){int b=ram[1]|~ram[0];b&=7;return (b&4)&&(b&3);}
static uint8_t rd(uint16_t a){
 int b=(ram[1]|~ram[0])&7;
 if(a>=0xe000){if(b&2){return krom[a-0xe000];}}
 else if(a>=0xd000&&a<0xe000){ if(b&3){ if(!(b&4))return crom[a&4095]; iolog[opc]|=1;
   if(a<0xd400){a&=63;if(a==0x11)return (vic[0x11]&0x7f)|((line&256)>>1);if(a==0x12)return line;if(a==0x19)return irqf|0x70|((irqf&vic[0x1a]&15)?0x80:0);if(a==0x1e){int v=spcol;spcol=0;return v;}if(a==0x1f){int v=bgcol;bgcol=0;return v;}return vic[a];}
   if(a<0xd800){a&=31;if(a==27||a==28)return totcyc*7>>3;return 0;}
   if(a<0xdc00)return col[a&1023]|0xf0;
   if(a<0xdd00){a&=15;switch(a){case 0:{uint8_t v=joy2;for(int i=0;i<8;i++)if(!(cia1[1]>>i&1)&&0)v=v;return v&(cia1[0]|~cia1[2]);}case 1:{uint8_t v=joy1;for(int i=0;i<8;i++)if(!(cia1[0]>>i&1))v&=~keys[i];return v;}case 4:return ta[0];case 5:return ta[0]>>8;case 6:return tb[0];case 7:return tb[0]>>8;case 13:{int v=icr1;icr1=0;return v|((v&imask1)?0x80:0);}}return cia1[a];}
   if(a<0xde00){return cia2[a&15];} return 0xff;}}
 else if(a>=0xa000&&a<0xc000&&(b&3)==3)return brom[a-0xa000];
 rdm[a]=1;return ram[a];}
static void wr(uint16_t a,uint8_t v){
 if(a>=0xd000&&a<0xe000&&io()){iolog[opc]|=2;
  if(a<0xd400){a&=63;if(a==0x19)irqf&=~v;else vic[a]=v;return;}
  if(a<0xd800){a&=31;sid[a]=v;if(nsid<2000000){sidlog[nsid].c=totcyc;sidlog[nsid].r=a;sidlog[nsid++].v=v;}return;}
  if(a<0xdc00){col[a&1023]=v&15;return;}
  if(a<0xdd00){a&=15;if(a==13){if(v==0){}if(v&128)imask1|=v&31;else imask1&=~v;}cia1[a]=v;if(a==14&&(v&16))ta[0]=cia1[4]|cia1[5]<<8;if(a==15&&(v&16))tb[0]=cia1[6]|cia1[7]<<8;return;}
  if(a<0xde00)cia2[a&15]=v;return;}
 wrm[a]=1;ram[a]=v;}
#include "cpu.h"
static void render(int l){ // l raster line; visible 0..311
 uint8_t*o=fb+l*384;uint8_t bc=vic[0x20]&15;memset(o,bc,384);
 int den=vic[0x11]&16,y=l-51; int rsel=vic[0x11]&8; int top=rsel?51:55,bot=rsel?251:247;
 uint16_t bank=(3-(cia2[0]&3))<<14; uint8_t fg[384];memset(fg,0,384);
 int ys=vic[0x11]&7,xs=vic[0x16]&7; int csel=vic[0x16]&8;int L=csel?24+8:31+8,R=csel?344+8:335+8;
 if(den&&l>=top&&l<bot){memset(o+L,vic[0x21]&15,R-L);
  int dy=l-48-ys; if(dy>=0){int row=dy>>3,sl=dy&7;if(row<25){
   uint16_t scr=bank+((vic[0x18]>>4)<<10),ch=bank+((vic[0x18]&14)<<10);int bmm=vic[0x11]&32,ecm=vic[0x11]&64,mcm=vic[0x16]&16;
   for(int c=0;c<40;c++){int i=row*40+c;uint8_t s=ram[scr+i],k=col[i];uint16_t ga=bmm?((bank+((vic[0x18]&8)<<10))+i*8+sl):ch+(ecm?s&63:s)*8+sl;
    uint8_t g=((ga&0x7000)==0x1000&&!(bank&0x4000))?crom[ga&4095]:ram[ga];
    int px0=32+xs+c*8;for(int p=0;p<8;p++){int xx=px0+p;if(xx<L||xx>=R)continue;int cc,f;
     if(mcm&&(bmm||(k&8))){int b=(g>>(6-(p&6)))&3;f=b>>1;if(bmm)cc=b==0?vic[0x21]:b==1?s>>4:b==2?s:k;else cc=b==3?k&7:vic[0x21+b];}
     else{int b=(g>>(7-p))&1;f=b;if(bmm)cc=b?s>>4:s;else cc=b?k:ecm?vic[0x21+(s>>6)]:vic[0x21];}
     o[xx]=cc&15;fg[xx]=f;}}}}}
 uint16_t scr=bank+((vic[0x18]>>4)<<10);uint8_t occ[384];memset(occ,0,384);
 for(int n=0;n<8;n++){if(!(vic[0x15]>>n&1))continue;int sy=vic[n*2+1],ye=vic[0x17]>>n&1;int d=(l-1-sy);if(d<0||d>=(ye?42:21))continue;if(ye)d>>=1;
  uint16_t sp=bank+ram[scr+0x3f8+n]*64+d*3;uint32_t bits=ram[sp]<<16|ram[sp+1]<<8|ram[sp+2];int x=vic[n*2]|(vic[0x10]>>n&1)<<8;x+=8;int xe=vic[0x1d]>>n&1,mc=vic[0x1c]>>n&1,pr=vic[0x1b]>>n&1;
  for(int p=0;p<(xe?48:24);p++){int q=xe?p>>1:p;int cc;if(mc){int b=(bits>>(22-(q&~1)))&3;if(!b)continue;cc=b==1?vic[0x25]:b==2?vic[0x27+n]:vic[0x26];}else{if(!(bits>>(23-q)&1))continue;cc=vic[0x27+n];}
   int xx=x+p;if(xx>=384)continue;if(fg[xx]){bgcol|=1<<n;}if(occ[xx]){spcol|=occ[xx]|1<<n;occ[xx]|=1<<n;continue;}occ[xx]=1<<n;if(xx<L||xx>=R||l<top||l>=bot)continue;if(pr&&fg[xx])continue;o[xx]=cc&15;}}
 if(spcol&&!(irqf&4))irqf|=0;
}
static void setname(void){loadlen=ram[0xb7];uint16_t a=ram[0xbb]|ram[0xbc]<<8;for(int i=0;i<loadlen&&i<63;i++)loadname[i]=ram[(uint16_t)(a+i)];loadname[loadlen<63?loadlen:63]=0;loadsa=ram[0xb9];}
void setregs(int pc,int a,int x,int y,int p,int s){PC=pc;A=a;X=x;Y=y;P=p;S=s;}
int getreg(int i){return i==0?PC:i==1?A:i==2?X:i==3?Y:i==4?P:i==5?S:i==6?line:i==7?jammed:0;}
void loadret(int ok,int x,int y){A=ok?0:4;X=x;Y=y;P=(P&~1)|!ok;PC=pull();PC|=pull()<<8;PC++;stop=0;}
void reset(void){ram[0]=0x2f;ram[1]=0x37;cia1[0]=0xff;cia1[2]=0xff;cia2[0]=3;S=0xff;P=FI;PC=krom[0x1ffc]|krom[0x1ffd]<<8;}
int lcyc; 
int runlines(int n){while(n>0){
  int budget=63; int ys=vic[0x11]&7; if((vic[0x11]&16)&&line>=48&&line<248&&(line&7)==ys)budget=23;
  if(line==(vic[0x12]|(vic[0x11]&128)<<1))irqf|=1;
  lcyc+=budget;
  while(lcyc>0){ if((((irqf&vic[0x1a]&15)||(icr1&imask1)))&&!(P&FI)){cyc=0;intr(0xfffe,0);lcyc-=cyc;totcyc+=cyc;depth++;}
   opc=PC; for(int i=0;i<nbp;i++)if(PC==bp[i]&&stop!=2){stop=2;return n;} if(stop==2)stop=0;
   if(trapload&&(PC==0xffd5||PC==0xffd8)&&(ram[1]&2)){loadpc=PC;setname();stop=1;return n;}
   if(!((PC>=0xe000&&(ram[1]&2))))ex[PC]=1; cyc=0;{int d0=depth,op0=(opc>=0xd000)?0:ram[opc];step();if(d0)prof[(opc>=0x9600&&opc<0x9881)?1:(opc>=0x41c0&&opc<0x4b00)?2:0]+=cyc;if(op0==0x40&&depth)depth--;}lcyc-=cyc;totcyc+=cyc;if(jammed)return n;
   if(cia1[14]&1){ta[0]-=cyc;if(ta[0]<0){ta[0]+=(cia1[4]|cia1[5]<<8)+1;icr1|=1;if(cia1[14]&8)cia1[14]&=~1;}}
   if(cia1[15]&1){tb[0]-=cyc;if(tb[0]<0){tb[0]+=(cia1[6]|cia1[7]<<8)+1;icr1|=2;if(cia1[15]&8)cia1[15]&=~1;}}
  }
  render(line); line++; if(line>=312)line=0; n--; if(line==0)return n;} return 0;}

void setirq(int l){line=l;irqf=0;imask1=0;if(cia1[13]&0x80)imask1=cia1[13]&31;ta[0]=cia1[4]|cia1[5]<<8;tb[0]=cia1[6]|cia1[7]<<8;}
