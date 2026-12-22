#include <cmath>
#include <algorithm>
using namespace std;
struct P {float x,y,z,c;};
extern "C" void draw(int w,int h,float* Z,float* C, P* verts, int* tri,int nt,int* edges,int ne,float S){
for(int k=0;k<nt;k++){
 P a=verts[tri[k*3]],b=verts[tri[k*3+1]],c=verts[tri[k*3+2]];
 float u=b.x-a.x,v=b.y-a.y,r=c.x-a.x,s=c.y-a.y,d=u*s-v*r;
 if(abs(d)<.00001f)continue;
 int x0=max(0,(int)min({a.x,b.x,c.x})),x1=min(w-1,(int)max({a.x,b.x,c.x}));
 int y0=max(0,(int)min({a.y,b.y,c.y})),y1=min(h-1,(int)max({a.y,b.y,c.y}));
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
 float i=((x-a.x)*s-(y-a.y)*r)/d,j=((y-a.y)*u-(x-a.x)*v)/d;
 if(i<-.00001||j<-.00001||i+j>1.00001)continue;
 int m=y*w+x;float z=a.z+i*(b.z-a.z)+j*(c.z-a.z);
 if(z>Z[m]){Z[m]=z;C[m]=a.c+i*(b.c-a.c)+j*(c.c-a.c);}
 }
}
for(int k=0;k<ne;k++){
 P a=verts[edges[k*2]],b=verts[edges[k*2+1]];
 float dx=b.x-a.x,dy=b.y-a.y,d=dx*dx+dy*dy+.0001;
 float f=S*.355f;
 int x0=max(0,(int)(min(a.x,b.x)-f)),x1=min(w-1,(int)(max(a.x,b.x)+f));
 int y0=max(0,(int)(min(a.y,b.y)-f)),y1=min(h-1,(int)(max(a.y,b.y)+f));
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
 float t=clamp(((x-a.x)*dx+(y-a.y)*dy)/d,0.f,1.f);
 float px=x-a.x-t*dx,py=y-a.y-t*dy;
 if(px*px+py*py>f*f)continue;
 int m=y*w+x;float z=a.z+t*(b.z-a.z);
 if(z+1.05f>=Z[m] && Z[m]>-500)C[m]=max(C[m],min(252.f,155+.98f*(a.c+t*(b.c-a.c))));
 }
}
}
