#pragma once
#include <TFT_eSPI.h>
#include "tajawal_font.h"

// English and Arabic labels drawn with the generated Tajawal subset.
// Arabic letters are joined, then the line is ordered for display.
// Keep deckScreenChar in step with desktop/deck/model.py screen_char.

struct ArabForm {
  uint16_t base;
  uint8_t join; // 0 none, 1 joins the previous letter only, 2 joins both sides
  uint16_t iso, fin, ini, med;
};

static const ArabForm kArab[] = {
  {0x0621,0, 0xFE80,0,0,0},
  {0x0622,1, 0xFE81,0xFE82,0,0},
  {0x0623,1, 0xFE83,0xFE84,0,0},
  {0x0624,1, 0xFE85,0xFE86,0,0},
  {0x0625,1, 0xFE87,0xFE88,0,0},
  {0x0626,2, 0xFE89,0xFE8A,0xFE8B,0xFE8C},
  {0x0627,1, 0xFE8D,0xFE8E,0,0},
  {0x0628,2, 0xFE8F,0xFE90,0xFE91,0xFE92},
  {0x0629,1, 0xFE93,0xFE94,0,0},
  {0x062A,2, 0xFE95,0xFE96,0xFE97,0xFE98},
  {0x062B,2, 0xFE99,0xFE9A,0xFE9B,0xFE9C},
  {0x062C,2, 0xFE9D,0xFE9E,0xFE9F,0xFEA0},
  {0x062D,2, 0xFEA1,0xFEA2,0xFEA3,0xFEA4},
  {0x062E,2, 0xFEA5,0xFEA6,0xFEA7,0xFEA8},
  {0x062F,1, 0xFEA9,0xFEAA,0,0},
  {0x0630,1, 0xFEAB,0xFEAC,0,0},
  {0x0631,1, 0xFEAD,0xFEAE,0,0},
  {0x0632,1, 0xFEAF,0xFEB0,0,0},
  {0x0633,2, 0xFEB1,0xFEB2,0xFEB3,0xFEB4},
  {0x0634,2, 0xFEB5,0xFEB6,0xFEB7,0xFEB8},
  {0x0635,2, 0xFEB9,0xFEBA,0xFEBB,0xFEBC},
  {0x0636,2, 0xFEBD,0xFEBE,0xFEBF,0xFEC0},
  {0x0637,2, 0xFEC1,0xFEC2,0xFEC3,0xFEC4},
  {0x0638,2, 0xFEC5,0xFEC6,0xFEC7,0xFEC8},
  {0x0639,2, 0xFEC9,0xFECA,0xFECB,0xFECC},
  {0x063A,2, 0xFECD,0xFECE,0xFECF,0xFED0},
  {0x0641,2, 0xFED1,0xFED2,0xFED3,0xFED4},
  {0x0642,2, 0xFED5,0xFED6,0xFED7,0xFED8},
  {0x0643,2, 0xFED9,0xFEDA,0xFEDB,0xFEDC},
  {0x0644,2, 0xFEDD,0xFEDE,0xFEDF,0xFEE0},
  {0x0645,2, 0xFEE1,0xFEE2,0xFEE3,0xFEE4},
  {0x0646,2, 0xFEE5,0xFEE6,0xFEE7,0xFEE8},
  {0x0647,2, 0xFEE9,0xFEEA,0xFEEB,0xFEEC},
  {0x0648,1, 0xFEED,0xFEEE,0,0},
  {0x0649,2, 0xFEEF,0xFEF0,0xFEEF,0xFEF0},
  {0x064A,2, 0xFEF1,0xFEF2,0xFEF3,0xFEF4},
};

static bool deckScreenChar(uint16_t cp){
  if(cp>=32&&cp<=126)return true;
  if(cp==0x060C||cp==0x061B||cp==0x061F||cp==0x0640)return true;
  if((cp>=0x0621&&cp<=0x063A)||(cp>=0x0641&&cp<=0x064A))return true;
  if(cp>=0x064B&&cp<=0x0652)return true;
  return cp>=0x0660&&cp<=0x0669;
}

static bool deckAcceptText(const char* s,int maxChars){
  if(!s||maxChars<1)return false;
  const uint8_t* p=(const uint8_t*)s;
  int n=0;bool visible=false;
  while(*p){
    uint16_t cp=0;int need=1;
    if(*p<0x80)cp=*p;
    else if((*p&0xE0)==0xC0){
      if((p[1]&0xC0)!=0x80)return false;
      cp=((p[0]&0x1F)<<6)|(p[1]&0x3F);need=2;
      if(cp<0x80)return false;
    }else if((*p&0xF0)==0xE0){
      if((p[1]&0xC0)!=0x80||(p[2]&0xC0)!=0x80)return false;
      cp=((p[0]&0x0F)<<12)|((p[1]&0x3F)<<6)|(p[2]&0x3F);need=3;
      if(cp<0x800)return false;
    }else return false;
    if(!deckScreenChar(cp))return false;
    if(++n>maxChars)return false;
    if(cp>32&&!(cp>=0x064B&&cp<=0x0652))visible=true;
    p+=need;
  }
  return visible;
}

static const DeckGlyph* deckGlyph(uint16_t cp){
  int lo=0,hi=kDeckGlyphCount-1;
  while(lo<=hi){
    int mid=(lo+hi)/2;uint16_t found=kDeckGlyphs[mid].cp;
    if(found==cp)return &kDeckGlyphs[mid];
    if(found<cp)lo=mid+1;else hi=mid-1;
  }
  return nullptr;
}

static bool deckMark(uint16_t cp){return cp>=0x064B&&cp<=0x0652;}

static const ArabForm* deckForm(uint16_t cp){
  for(size_t i=0;i<sizeof(kArab)/sizeof(kArab[0]);++i)if(kArab[i].base==cp)return &kArab[i];
  return nullptr;
}

static int deckJoin(uint16_t cp){
  if(cp==0x0640)return 2;
  const ArabForm* form=deckForm(cp);
  return form?form->join:0;
}

static int deckNeighbor(const uint16_t* in,int n,int i,int step){
  for(int j=i+step;j>=0&&j<n;j+=step)if(!deckMark(in[j]))return j;
  return -1;
}

static uint16_t deckLamAlef(uint16_t next,bool prevJoins){
  uint16_t iso=0,fin=0;
  if(next==0x0622){iso=0xFEF5;fin=0xFEF6;}
  else if(next==0x0623){iso=0xFEF7;fin=0xFEF8;}
  else if(next==0x0625){iso=0xFEF9;fin=0xFEFA;}
  else if(next==0x0627){iso=0xFEFB;fin=0xFEFC;}
  else return 0;
  return prevJoins?fin:iso;
}

static int deckShape(const uint16_t* in,int n,uint16_t* out){
  int count=0;
  for(int i=0;i<n&&count<48;){
    uint16_t cp=in[i];
    if(deckMark(cp)){++i;continue;}
    int next=deckNeighbor(in,n,i,1),prev=deckNeighbor(in,n,i,-1);
    bool prevOn=prev>=0&&deckJoin(in[prev])==2;
    bool nextOn=next>=0&&deckJoin(in[next])>=1;
    if(cp==0x0644&&next>=0){
      uint16_t lig=deckLamAlef(in[next],prevOn);
      if(lig){out[count++]=lig;i=next+1;continue;}
    }
    if(cp==0x0640||!deckForm(cp)){out[count++]=cp;++i;continue;}
    const ArabForm* form=deckForm(cp);
    int kind=form->join;uint16_t shaped=form->iso;
    if(kind==2&&prevOn&&nextOn)shaped=form->med;
    else if((kind==2||kind==1)&&prevOn)shaped=form->fin;
    else if(kind==2&&nextOn)shaped=form->ini;
    if(!shaped)shaped=form->iso?form->iso:cp;
    out[count++]=shaped;++i;
  }
  return count;
}

static int deckStrong(uint16_t cp){
  if((cp>='A'&&cp<='Z')||(cp>='a'&&cp<='z')||(cp>='0'&&cp<='9'))return 1;
  if((cp>=0x0600&&cp<=0x06FF)||(cp>=0xFB50&&cp<=0xFEFF))return 2;
  return 0;
}

static int deckOrder(uint16_t* cps,int n){
  if(n<=1)return n;
  int base=1;
  for(int i=0;i<n;++i){int s=deckStrong(cps[i]);if(s){base=s;break;}}
  uint8_t dir[48];int last=base;
  for(int i=0;i<n;++i){int s=deckStrong(cps[i]);if(s)last=s;dir[i]=s?s:last;}
  int start[24],len[24],kind[24],runs=0;
  for(int i=0;i<n&&runs<24;){
    int j=i;while(j<n&&dir[j]==dir[i])++j;
    start[runs]=i;len[runs]=j-i;kind[runs]=dir[i];++runs;i=j;
  }
  uint16_t tmp[48];int pos=0;
  for(int step=0;step<runs;++step){
    int r=base==2?runs-1-step:step;
    if(kind[r]==2){for(int k=len[r]-1;k>=0&&pos<48;--k)tmp[pos++]=cps[start[r]+k];}
    else for(int k=0;k<len[r]&&pos<48;++k)tmp[pos++]=cps[start[r]+k];
  }
  for(int i=0;i<pos;++i)cps[i]=tmp[i];
  return pos;
}

static int deckDecode(const char* s,uint16_t* out,int cap){
  const uint8_t* p=(const uint8_t*)s;int n=0;
  while(p&&*p&&n<cap){
    uint16_t cp=0;int need=1;
    if(*p<0x80)cp=*p;
    else if((*p&0xE0)==0xC0&&(p[1]&0xC0)==0x80){cp=((p[0]&0x1F)<<6)|(p[1]&0x3F);need=2;}
    else if((*p&0xF0)==0xE0&&(p[1]&0xC0)==0x80&&(p[2]&0xC0)==0x80){cp=((p[0]&0x0F)<<12)|((p[1]&0x3F)<<6)|(p[2]&0x3F);need=3;}
    else break;
    out[n++]=cp;p+=need;
  }
  return n;
}

static int deckPrepare(const char* s,uint16_t* visual){
  uint16_t logical[48];
  int n=deckDecode(s?s:"",logical,48);
  int count=deckShape(logical,n,visual);
  return deckOrder(visual,count);
}

static int deckAdvance(const uint16_t* cps,int n){
  int width=0;
  for(int i=0;i<n;++i){const DeckGlyph* g=deckGlyph(cps[i]);width+=g?g->adv:4;}
  return width;
}

static int deckMeasure(const char* text){
  uint16_t visual[48];
  return deckAdvance(visual,deckPrepare(text,visual));
}

// align: 0 left, 1 center, 2 right. y is the top of the line.
static int deckText(TFT_eSPI& tft,const char* text,int x,int y,uint16_t color,uint8_t align){
  uint16_t visual[48];
  int n=deckPrepare(text,visual);
  int width=deckAdvance(visual,n);
  int pen=align==1?x-width/2:align==2?x-width:x;
  for(int i=0;i<n;++i){
    const DeckGlyph* g=deckGlyph(visual[i]);
    int adv=g?g->adv:4;
    if(g&&g->w&&g->h)tft.drawBitmap(pen+g->x,y+g->y,kDeckBits+g->off,g->w,g->h,color);
    pen+=adv;
  }
  return width;
}
