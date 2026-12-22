// 6502 core with common illegals. needs rd(), wr() defined
static uint8_t A,X,Y,S,P; static uint16_t PC; static int cyc; static int jammed;
#define FC 1
#define FZ 2
#define FI 4
#define FD 8
#define FB 16
#define FV 64
#define FN 128
static inline void nz(uint8_t v){P=(P&~(FN|FZ))|(v&FN)|(v?0:FZ);}
static void push(uint8_t v){wr(0x100+S--,v);} static uint8_t pull(void){return rd(0x100+ ++S);}
static const uint8_t CY[256]={
7,6,2,8,3,3,5,5,3,2,2,2,4,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
6,6,2,8,3,3,5,5,4,2,2,2,4,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
6,6,2,8,3,3,5,5,3,2,2,2,3,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
6,6,2,8,3,3,5,5,4,2,2,2,5,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
2,6,2,6,3,3,3,3,2,2,2,2,4,4,4,4,2,6,2,6,4,4,4,4,2,5,2,5,5,5,5,5,
2,6,2,6,3,3,3,3,2,2,2,2,4,4,4,4,2,5,2,5,4,4,4,4,2,4,2,4,4,4,4,4,
2,6,2,8,3,3,5,5,2,2,2,2,4,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
2,6,2,8,3,3,5,5,2,2,2,2,4,4,6,6,2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7};
static uint8_t f8(void){return rd(PC++);} static uint16_t f16(void){uint16_t l=f8();return l|f8()<<8;}
static void adc(uint8_t m){int c=P&1;
 if(P&FD){int lo=(A&15)+(m&15)+c,hi=(A>>4)+(m>>4);if(lo>9)lo+=6;if(lo>15)hi++;P&=~(FC|FV|FN|FZ);if(!((A+m+c)&255))P|=FZ;if(hi&8)P|=FN;if(~(A^m)&(A^(hi<<4))&0x80)P|=FV;if(hi>9)hi+=6;if(hi>15)P|=FC;A=hi<<4|(lo&15);}
 else{int r=A+m+c;P&=~(FC|FV);if(r>255)P|=FC;if(~(A^m)&(A^r)&0x80)P|=FV;A=r;nz(A);}}
static void sbc(uint8_t m){int c=P&1;int r=A-m-!c;
 if(P&FD){int lo=(A&15)-(m&15)-!c,hi=(A>>4)-(m>>4);if(lo<0){lo-=6;hi--;}if(hi<0)hi-=6;P&=~(FC|FV);if(r>=0)P|=FC;if((A^m)&(A^r)&0x80)P|=FV;nz(r);A=hi<<4|(lo&15);}
 else{P&=~(FC|FV);if(r>=0)P|=FC;if((A^m)&(A^r)&0x80)P|=FV;A=r;nz(A);}}
static void cmp(uint8_t r,uint8_t m){P&=~FC;if(r>=m)P|=FC;nz(r-m);}
static uint8_t asl(uint8_t v){P=(P&~1)|v>>7;v<<=1;nz(v);return v;} static uint8_t lsr(uint8_t v){P=(P&~1)|(v&1);v>>=1;nz(v);return v;}
static uint8_t rol(uint8_t v){int c=P&1;P=(P&~1)|v>>7;v=v<<1|c;nz(v);return v;} static uint8_t ror(uint8_t v){int c=P&1;P=(P&~1)|(v&1);v=v>>1|c<<7;nz(v);return v;}
static int px;
static uint16_t ea(int op){int m=op&0x1f,zy=((op&0xc0)==0x80)&&(op&2);uint16_t a,b;px=0;
 switch(m){case 1:case 3:a=f8()+X;return rd(a&255)|rd((a+1)&255)<<8;
 case 4:case 5:case 6:case 7:return f8();
 case 9:case 0:case 2:case 11:return PC++;
 case 12:case 13:case 14:case 15:return f16();
 case 0x11:case 0x13:a=f8();b=rd(a)|rd((a+1)&255)<<8;a=b+Y;px=(a^b)>>8!=0;return a;
 case 0x14:case 0x15:return (f8()+X)&255; case 0x16:case 0x17:return (f8()+(zy?Y:X))&255;
 case 0x19:case 0x1b:b=f16();a=b+Y;px=(a^b)>>8!=0;return a;
 case 0x1c:case 0x1d:b=f16();a=b+X;px=(a^b)>>8!=0;return a;
 case 0x1e:case 0x1f:b=f16();a=b+(zy?Y:X);px=(a^b)>>8!=0;return a;}
 return 0;}
static void intr(uint16_t v,int b){push(PC>>8);push(PC);push((P&~FB)|0x20|(b?FB:0));P|=FI;PC=rd(v)|rd(v+1)<<8;cyc+=7;}
static void step(void){uint8_t op=f8();cyc+=CY[op];uint16_t e;uint8_t v;
 if((op&0x1f)==0x10){int8_t d=f8();static const uint8_t fl[4]={FN,FV,FC,FZ};int t=!!(P&fl[op>>6]);if(t==!!(op&0x20)){uint16_t n=PC+d;cyc+=1+((n^PC)>>8!=0);PC=n;}return;}
 switch(op){
 case 0:PC++;cyc-=7;intr(0xfffe,1);return; case 0x20:e=f16();PC--;push(PC>>8);push(PC);PC=e;return;
 case 0x40:P=pull();PC=pull();PC|=pull()<<8;return; case 0x60:PC=pull();PC|=pull()<<8;PC++;return;
 case 0x4c:PC=f16();return; case 0x6c:e=f16();PC=rd(e)|rd((e&0xff00)|((e+1)&255))<<8;return;
 case 0x08:push(P|0x30);return;case 0x28:P=pull();return;case 0x48:push(A);return;case 0x68:A=pull();nz(A);return;
 case 0x18:P&=~FC;return;case 0x38:P|=FC;return;case 0x58:P&=~FI;return;case 0x78:P|=FI;return;case 0xb8:P&=~FV;return;case 0xd8:P&=~FD;return;case 0xf8:P|=FD;return;
 case 0x88:nz(--Y);return;case 0xa8:nz(Y=A);return;case 0xc8:nz(++Y);return;case 0xe8:nz(++X);return;case 0xca:nz(--X);return;
 case 0x8a:nz(A=X);return;case 0x98:nz(A=Y);return;case 0x9a:S=X;return;case 0xaa:nz(X=A);return;case 0xba:nz(X=S);return;
 case 0x0a:A=asl(A);return;case 0x2a:A=rol(A);return;case 0x4a:A=lsr(A);return;case 0x6a:A=ror(A);return;
 case 0xea:case 0x1a:case 0x3a:case 0x5a:case 0x7a:case 0xda:case 0xfa:return;}
 int m=op&0x1f;if(op!=0x02&&(op&0x9f)==0x02||m==0x12){jammed=1;PC--;return;}
 e=ea(op);
 int g=op&3,o=op>>5;
 if(g==1){ if(op==0x89)return; if(o==4){wr(e,A);return;} cyc+=px;v=rd(e);switch(o){case 0:nz(A|=v);break;case 1:nz(A&=v);break;case 2:nz(A^=v);break;case 3:adc(v);break;case 5:nz(A=v);break;case 6:cmp(A,v);break;case 7:sbc(v);}return;}
 if(g==2){switch(o){case 4:if(m!=2)wr(e,X);return;case 5:cyc+=px;nz(X=rd(e));return;case 7:if(m==2)return;}
  v=rd(e);wr(e,v);switch(o){case 0:v=asl(v);break;case 1:v=rol(v);break;case 2:v=lsr(v);break;case 3:v=ror(v);break;case 6:nz(--v);break;case 7:nz(++v);}wr(e,v);return;}
 if(g==0){switch(op){case 0x24:case 0x2c:v=rd(e);P=(P&~(FN|FV|FZ))|(v&0xc0)|((v&A)?0:FZ);return;case 0x84:case 0x8c:case 0x94:wr(e,Y);return;
  case 0xa0:case 0xa4:case 0xac:case 0xb4:case 0xbc:cyc+=px;nz(Y=rd(e));return;case 0xc0:case 0xc4:case 0xcc:cmp(Y,rd(e));return;case 0xe0:case 0xe4:case 0xec:cmp(X,rd(e));return;}return;}
 if(m==11){v=rd(e);switch(o){case 0:case 1:nz(A&=v);P=(P&~1)|A>>7;return;case 2:A=lsr(A&v);return;case 3:A=ror(A&v);return;case 6:{int r=(A&X)-v;P=(P&~1)|(r>=0);X=r;nz(X);return;}case 7:sbc(v);return;case 5:nz(A=X=v);return;}return;}
 if(o==4){wr(e,A&X);return;} if(o==5){cyc+=px;nz(A=X=rd(e));return;}
 v=rd(e);wr(e,v);switch(o){case 0:v=asl(v);wr(e,v);nz(A|=v);return;case 1:v=rol(v);wr(e,v);nz(A&=v);return;case 2:v=lsr(v);wr(e,v);nz(A^=v);return;case 3:v=ror(v);wr(e,v);adc(v);return;case 6:v--;wr(e,v);cmp(A,v);return;case 7:v++;wr(e,v);sbc(v);return;}
}
