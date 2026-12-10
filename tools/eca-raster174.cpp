#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
extern "C" void render(int w,int h,int nt,const float* p,const float* n,const uint32_t* f,uint8_t* out){
 std::vector<float> z(w*h,-1e30f);
 for(int t=0;t<nt;t++){
  auto a=f[3*t],b=f[3*t+1],c=f[3*t+2];
  float x0=p[3*a],y0=p[3*a+1],x1=p[3*b],y1=p[3*b+1],x2=p[3*c],y2=p[3*c+1];
  float den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2);if(std::abs(den)<1e-9)continue;
  int xl=std::max(0,(int)std::floor(std::min({x0,x1,x2}))),xh=std::min(w-1,(int)std::ceil(std::max({x0,x1,x2})));
  int yl=std::max(0,(int)std::floor(std::min({y0,y1,y2}))),yh=std::min(h-1,(int)std::ceil(std::max({y0,y1,y2})));
  for(int y=yl;y<=yh;y++)for(int x=xl;x<=xh;x++){
   float u=((y1-y2)*(x+.5f-x2)+(x2-x1)*(y+.5f-y2))/den,v=((y2-y0)*(x+.5f-x2)+(x0-x2)*(y+.5f-y2))/den,k=1-u-v;if(u<0||v<0||k<0)continue;
   float d=u*p[3*a+2]+v*p[3*b+2]+k*p[3*c+2];int i=y*w+x;if(d<=z[i])continue;z[i]=d;
   float nx=u*n[3*a]+v*n[3*b]+k*n[3*c],ny=u*n[3*a+1]+v*n[3*b+1]+k*n[3*c+1],nz=u*n[3*a+2]+v*n[3*b+2]+k*n[3*c+2];float len=std::sqrt(nx*nx+ny*ny+nz*nz);float l=std::max(0.f,(.3f*nx-.4f*ny+.8660254f*nz)/std::max(1e-12f,len));float s=.32f+.68f*l;
   out[3*i]=(uint8_t)(233*s);out[3*i+1]=(uint8_t)(132*s);out[3*i+2]=(uint8_t)(114*s);
  }
 }
}
