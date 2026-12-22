#include <stdint.h>
#include <string.h>
#include <stdio.h>
uint8_t mem[65536],rom[131072],mar[32],tia[32],swcha=0xff,swchb=0x0b,inpt[6]={0,0,0,0,0x80,0x80},bank;
uint8_t pokey[16],snap[65536];uint16_t snpc;int snaps; /* copy of memory taken when PC==snpc */
uint32_t frame,tot;int line,wsync,overdma,maxdma,vbl;uint16_t ring[4096];uint8_t rsp[4096];int rp;int stopped;
uint16_t bp;int bphit;uint8_t ex[65536];uint16_t badpc,badad;uint8_t fbuf[263*160];
int cycA,cycI;/*busy/idle*/ uint8_t lineidle;
static uint16_t opc;uint32_t pcy[8][65536];
static uint8_t rd(uint16_t a){
 if(a>=0xc000)return rom[7*0x4000+(a&0x3fff)]; if(a>=0x8000)return rom[bank*0x4000+(a&0x3fff)]; if(a>=0x4000)return mem[a];
 if(a<0x40||(a>=0x100&&a<0x140)){a&=0x3f;if(a==0x28)return vbl?0x80:0;if(a>=8&&a<14)return inpt[a-8];return 0;}
 if(a<0x200)return mem[0x2000+a]; if(a<0x300){if((a&3)==0)return swcha;if((a&3)==2)return swchb;return 0;}
 if(a>=0x1800&&a<0x2800)return mem[a]; if(!badpc){badpc=opc;badad=a;} return 0;}
int minS=255;uint16_t wad,wpc;int wval=-1;static uint16_t PC;
static void wr(uint16_t a,uint8_t v){if(a==wad&&(wval<0||v==wval))wpc=ring[(rp-1)&4095];
 if(a>=0xc000)return; if(a>=0x8000){bank=v&7;return;} if(a>=0x4000){mem[a]=v;return;}
 if(a<0x40||(a>=0x100&&a<0x140)){a&=0x3f;if(a<0x20)tia[a]=v;else{mar[a-0x20]=v;if(a==0x24)wsync=1;}return;}
 if(a<0x200){mem[0x2000+a]=v;return;} if(a<0x300)return; if(a>=0x450&&a<0x460){pokey[a-0x450]=v;return;}
 if(a>=0x1800&&a<0x2800){mem[a]=v;return;} if(!badpc){badpc=opc;badad=a;}}
#include "cpu.h"
static uint8_t mrd(uint16_t a){return rd(a);}
uint32_t *slog;int nslog;
int prof[8];uint16_t zpBUSY;
static int dl(uint16_t a,int off,int holey,int ln){ // returns dma cycles, renders 160A/320A as 160
 int c=0;uint8_t*o=fbuf+ln*160;int rm=mar[0x1c]&3;
 for(int n=0;n<60;n++){uint8_t b0=mrd(a),b1=mrd(a+1);if(!(b1&0x5f)){c+=0;break;}
  int w,x,p,ind=0;uint16_t g;if(b1&0x1f){w=32-(b1&31);p=b1>>5;g=b0|mrd(a+2)<<8;x=mrd(a+3);a+=4;c+=8;}
  else{ind=b1&0x20;g=b0|mrd(a+2)<<8;w=32-(mrd(a+3)&31);p=mrd(a+3)>>5;x=mrd(a+4);a+=5;c+=10;}
  for(int i=0;i<w;i++){uint16_t ga;if(ind){ga=(mrd(g+i)|((mar[0x14]+off)<<8));c+=6;}else{ga=g+i+(off<<8);c+=3;}
   uint8_t d;if(holey&&(ga&0x8800)==0x8800)d=0,c-=0;else d=mrd(ga);
   for(int q=0;q<4;q++){int v;if(rm==3){v=((d>>(7-2*q))&1)|((d>>(6-2*q))&1);v=v?2:0;}else v=(d>>(6-2*q))&3;int xx=(x+i*4+q)&255;if(v&&xx<160)o[xx]=mar[p*4+v];}}
 }return c;}
void reset78(void){S=0xfd;P=4;bank=0;PC=rd(0xfffc)|rd(0xfffd)<<8;}
void frame78(void){ uint16_t dll=0;int off=0,zl=0;uint16_t dlp=0;int holey=0;int dmaon=0;
 for(line=0;line<263;line++){ int nmi=0,dma=0;vbl=line<16||line>=259;
  dmaon=(mar[0x1c]&0x60)==0x40;
  if(line==16){dll=mar[0x0c]<<8|mar[0x10];zl=0;}
  if(line<243+16)memset(fbuf+line*160,mar[0],160);
  if(line>=16&&line<259&&dmaon){ if(zl==0){uint8_t b=mrd(dll);dlp=mrd(dll+1)<<8|mrd(dll+2);dll+=3;off=b&15;zl=off+1;holey=b&0x20;if(b&0x80)nmi=1;dma+=8;}
   dma+=16+dl(dlp,off,holey,line);off--;zl--; }
  if(dma>maxdma)maxdma=dma; if(dma>420)overdma++;
  int budget=(454-dma)/4; static int lc;lc+=budget;if(lc<0)lc=0;if(nmi){cyc=0;intr(0xfffa,0);lc-=cyc;}
  wsync=0;
  while(lc>0){opc=PC;ring[rp&4095]=PC;rsp[rp&4095]=S;rp++;if(bp&&PC==bp){bphit++;}if(snpc&&PC==snpc){memcpy(snap,mem,65536);memcpy(snap+0x450,pokey,16);snaps++;}ex[PC]=1;cyc=0;int bz=mem[0x2000+0x71];step();lc-=cyc;tot+=cyc;pcy[bank&7][opc]+=cyc;if(S<minS)minS=S;if(bz)cycA+=cyc;else cycI+=cyc;
   if(jammed||badpc){stopped=1;return;} if(wsync){lc=0;wsync=0;}}
 }frame++;}
int reg(int i){return i==0?PC:i==1?A:i==2?X:i==3?Y:i==4?P:S;}
void setpc(int p){PC=p;}
