#pragma once
#include <cmath>
#include <cstdint>
// Portable math shared by firmware and native C++ unit tests.
namespace DeckMath {
struct Point { float x, y; };
struct Affine { float a=0,b=0,c=0,d=0,e=0,f=0; };
inline Point transform(const Affine& m, Point p) {
  return {m.a*p.x+m.b*p.y+m.c,m.d*p.x+m.e*p.y+m.f};
}
inline bool solve(const Point raw[3], const Point dst[3], Affine& out) {
  float x1=raw[0].x,y1=raw[0].y,x2=raw[1].x,y2=raw[1].y,x3=raw[2].x,y3=raw[2].y;
  float det=x1*(y2-y3)+x2*(y3-y1)+x3*(y1-y2);
  if (!std::isfinite(det)||std::fabs(det)<20000.f) return false;
  auto coef=[&](float z1,float z2,float z3,float& a,float& b,float& c) {
    a=(z1*(y2-y3)+z2*(y3-y1)+z3*(y1-y2))/det;
    b=(z1*(x3-x2)+z2*(x1-x3)+z3*(x2-x1))/det;
    c=(z1*(x2*y3-x3*y2)+z2*(x3*y1-x1*y3)+z3*(x1*y2-x2*y1))/det;
  };
  coef(dst[0].x,dst[1].x,dst[2].x,out.a,out.b,out.c);
  coef(dst[0].y,dst[1].y,dst[2].y,out.d,out.e,out.f);
  return std::isfinite(out.a)&&std::isfinite(out.b)&&std::isfinite(out.c)&&std::isfinite(out.d)&&std::isfinite(out.e)&&std::isfinite(out.f);
}
// Landscape 320×240 page. Key 0 is the top-left key with USB-C on the right.
inline void keyRect(int i, int& left, int& top) {
  left = 8 + (i % 3) * 104;
  top = 44 + (i / 3) * 89;
}
inline int hitTest(int x,int y) {
  for(int i=0;i<6;++i) {
    int left, top;
    keyRect(i, left, top);
    if(x>=left&&x<left+96&&y>=top&&y<top+79)return i;
  }
  return -1;
}
inline int hexDigit(char c) {
  if(c>='0'&&c<='9')return c-'0';
  if(c>='a'&&c<='f')return c-'a'+10;
  if(c>='A'&&c<='F')return c-'A'+10;
  return -1;
}
inline bool parseColor(const char* s,uint32_t& rgb) {
  if(!s||s[0]!='#')return false;
  uint32_t value=0;
  for(int i=1;i<=6;++i) {int n=hexDigit(s[i]);if(n<0)return false;value=(value<<4)|n;}
  if(s[7]!='\0')return false;
  rgb=value;return true;
}
inline uint16_t rgb565(uint32_t rgb) {
  return ((rgb>>8)&0xF800)|((rgb>>5)&0x07E0)|((rgb>>3)&0x001F);
}
}
