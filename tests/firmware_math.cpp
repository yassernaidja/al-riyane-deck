#include "../firmware/include/deck_math.h"
#include <cassert>
#include <iostream>
#include <cmath>
int main(){
  using namespace DeckMath;
  assert(hitTest(8,44)==0);assert(hitTest(103,122)==0);assert(hitTest(104,44)==-1);
  assert(hitTest(112,44)==1);assert(hitTest(216,133)==5);assert(hitTest(312,211)==-1);
  assert(hitTest(100,130)==-1);assert(hitTest(-1,100)==-1);assert(hitTest(200,239)==-1);
  // Rotated, reversed raw axes are calibrated without hard-coded orientation.
  Point raw[3]={{3800,300},{3800,3700},{400,300}};
  Point dst[3]={{20,48},{300,48},{20,217}};Affine m;
  assert(solve(raw,dst,m));
  for(int i=0;i<3;++i){auto p=transform(m,raw[i]);assert(std::fabs(p.x-dst[i].x)<.01f);assert(std::fabs(p.y-dst[i].y)<.01f);}
  auto p=transform(m,{400,3700});assert(std::fabs(p.x-300)<.01f);assert(std::fabs(p.y-217)<.01f);
  Point collinear[3]={{0,0},{10,10},{20,20}};assert(!solve(collinear,dst,m));
  Point skewed[3]={{350,400},{3500,550},{450,3600}};assert(solve(skewed,dst,m));
  for(int i=0;i<3;++i){auto q=transform(m,skewed[i]);assert(std::fabs(q.x-dst[i].x)<.02f);assert(std::fabs(q.y-dst[i].y)<.02f);}
  uint32_t rgb=0;assert(parseColor("#E0465F",rgb)&&rgb==0xE0465F);assert(parseColor("#abcdef",rgb)&&rgb==0xABCDEF);
  assert(!parseColor("#12345",rgb));assert(!parseColor("#ZZ0000",rgb));assert(!parseColor(nullptr,rgb));
  assert(rgb565(0xFFFFFF)==0xFFFF);assert(rgb565(0)==0);assert(rgb565(0xFF0000)==0xF800);
  std::cout<<"Firmware portable logic: hit testing, affine calibration, degenerate rejection, colors passed.\n";
}
