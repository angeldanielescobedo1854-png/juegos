// Horneador de luz propio: luz directa con sombras + dos rebotes difusos + oclusion.
// g++ -O3 -march=native -fopenmp hornear.cpp -o hornear ; ./hornear escena.bin luzmapa.rgb volumen.rgb
#include <cstdio>
#include <cstdint>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
using namespace std; typedef float F;
struct V{F x,y,z;V(F a=0,F b=0,F c=0):x(a),y(b),z(c){}V operator+(V o)const{return{x+o.x,y+o.y,z+o.z};}V operator-(V o)const{return{x-o.x,y-o.y,z-o.z};}V operator*(F s)const{return{x*s,y*s,z*s};}F operator[](int i)const{return i==0?x:i==1?y:z;}};
F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}F len(V a){return sqrtf(dot(a,a));}V nrm(V a){return a*(1/max(len(a),1e-9f));}
struct Sala{int zona,ext;F b[6];int nx,nz,ax,az;};struct Carta{int sala;V o,u,v,n;F w,h;int px,py,pw,ph;};struct Luz{int t,sala,g;F i;V p,u,v,n;};
struct Tri{V a,e1,e2;int c;};struct Nodo{F lo[3],hi[3];int izq,n;};
vector<Sala>S;vector<Carta>C;vector<Luz>L;vector<Tri>T;vector<Nodo>N;
const int A=2048,VX=256,VY=6,VZ=192;const F PI=3.14159265f;V LUNA=nrm({-.45f,.55f,.62f});
struct Rng{uint32_t s;F f(){s^=s<<13;s^=s>>17;s^=s<<5;return (s>>8)*(1.f/16777216.f);}};
void bvh(){int n=T.size();vector<V>ce(n);for(int i=0;i<n;i++)ce[i]=T[i].a+(T[i].e1+T[i].e2)*(1/3.f);vector<int>id(n);for(int i=0;i<n;i++)id[i]=i;N.push_back({});struct It{int no,a,b;};vector<It>st{{0,0,n}};
 while(st.size()){It q=st.back();st.pop_back();Nodo nd;F cl[3],ch[3];for(int k=0;k<3;k++){nd.lo[k]=cl[k]=1e9;nd.hi[k]=ch[k]=-1e9;}
  for(int i=q.a;i<q.b;i++){Tri&t=T[id[i]];V p[3]={t.a,t.a+t.e1,t.a+t.e2};for(auto&w:p)for(int k=0;k<3;k++){nd.lo[k]=min(nd.lo[k],w[k]-1e-4f);nd.hi[k]=max(nd.hi[k],w[k]+1e-4f);}for(int k=0;k<3;k++){cl[k]=min(cl[k],ce[id[i]][k]);ch[k]=max(ch[k],ce[id[i]][k]);}}
  int m=q.b-q.a;int ax=0;for(int k=1;k<3;k++)if(ch[k]-cl[k]>ch[ax]-cl[ax])ax=k;
  if(m<=4||ch[ax]-cl[ax]<1e-6f){nd.izq=q.a;nd.n=m;N[q.no]=nd;continue;}
  // SAH por cubetas
  const int B=12;F mejor=1e30;int cor=-1;struct Bk{F lo[3],hi[3];int n;}bk[B];for(auto&b:bk){b.n=0;for(int k=0;k<3;k++){b.lo[k]=1e9;b.hi[k]=-1e9;}}F esc=B*.9999f/(ch[ax]-cl[ax]);
  for(int i=q.a;i<q.b;i++){Bk&b=bk[int((ce[id[i]][ax]-cl[ax])*esc)];b.n++;Tri&t=T[id[i]];V p[3]={t.a,t.a+t.e1,t.a+t.e2};for(auto&w:p)for(int k=0;k<3;k++){b.lo[k]=min(b.lo[k],w[k]);b.hi[k]=max(b.hi[k],w[k]);}}
  auto ar=[](F*l,F*h){F a=h[0]-l[0],b=h[1]-l[1],c=h[2]-l[2];return a<0?0:a*b+b*c+c*a;};
  for(int s=1;s<B;s++){F l1[3]={1e9,1e9,1e9},h1[3]={-1e9,-1e9,-1e9},l2[3]={1e9,1e9,1e9},h2[3]={-1e9,-1e9,-1e9};int n1=0,n2=0;for(int j=0;j<B;j++){F*l=j<s?l1:l2,*h=j<s?h1:h2;(j<s?n1:n2)+=bk[j].n;for(int k=0;k<3;k++){l[k]=min(l[k],bk[j].lo[k]);h[k]=max(h[k],bk[j].hi[k]);}}if(!n1||!n2)continue;F c=ar(l1,h1)*n1+ar(l2,h2)*n2;if(c<mejor){mejor=c;cor=s;}}
  int mid;if(cor<0){mid=(q.a+q.b)/2;}else mid=partition(id.begin()+q.a,id.begin()+q.b,[&](int i){return int((ce[i][ax]-cl[ax])*esc)<cor;})-id.begin();
  if(mid==q.a||mid==q.b)mid=(q.a+q.b)/2;nd.n=0;nd.izq=N.size();N[q.no]=nd;N.push_back({});N.push_back({});st.push_back({nd.izq,q.a,mid});st.push_back({nd.izq+1,mid,q.b});}
 vector<Tri>T2(n);for(int i=0;i<n;i++)T2[i]=T[id[i]];T.swap(T2);}
inline bool caja(const Nodo&n,V o,V iv,F tm){F t0=0,t1=tm;for(int k=0;k<3;k++){F a=(n.lo[k]-o[k])*iv[k],b=(n.hi[k]-o[k])*iv[k];if(a>b)swap(a,b);t0=max(t0,a);t1=min(t1,b);}return t0<=t1;}
int traza(V o,V d,F&tm,bool any){V iv(1/(fabsf(d.x)<1e-8f?1e-8f:d.x),1/(fabsf(d.y)<1e-8f?1e-8f:d.y),1/(fabsf(d.z)<1e-8f?1e-8f:d.z));int st[64],sp=0,r=-1;st[sp++]=0;
 while(sp){const Nodo&n=N[st[--sp]];if(!caja(n,o,iv,tm))continue;if(n.n){for(int i=n.izq;i<n.izq+n.n;i++){const Tri&t=T[i];V p=cross(d,t.e2);F de=dot(t.e1,p);if(fabsf(de)<1e-9f)continue;F q=1/de;V s=o-t.a;F u=dot(s,p)*q;if(u<0||u>1)continue;V w=cross(s,t.e1);F v=dot(d,w)*q;if(v<0||u+v>1)continue;F h=dot(t.e2,w)*q;if(h>1e-4f&&h<tm){tm=h;r=i;if(any)return r;}}}else{st[sp++]=n.izq;st[sp++]=n.izq+1;}}return r;}
bool libre(V a,V b){V d=b-a;F l=len(d);F t=l-.012f;if(t<=0)return true;return traza(a,d*(1/l),t,true)<0;}
V coseno(V n,F a,F b){F r=sqrtf(a),f=2*PI*b;V t=nrm(cross(fabsf(n.y)>.9f?V(1,0,0):V(0,1,0),n)),s=cross(n,t);return nrm(t*(r*cosf(f))+s*(r*sinf(f))+n*sqrtf(max(0.f,1-a)));}
// irradiancia directa en p con normal n (n=0 => promedio esferico)
void directa(V p,V n,int zona,int ns,Rng&r,F*o){bool om=dot(n,n)<.5f;
 for(auto&l:L){if(S[l.sala].zona!=zona)continue;F s=0;int m=l.t==0?ns*ns:l.t==2||l.t==3?ns:max(2,ns);
  for(int i=0;i<m;i++){
   if(l.t==0){F a=((i%ns)+r.f())/ns*2-1,b=((i/ns)+r.f())/ns*2-1;V q=l.p+l.u*a+l.v*b;V d=q-p;F d2=dot(d,d);F di=sqrtf(d2);d=d*(1/di);F cl=-dot(d,l.n),cs=om?.25f:dot(d,n);if(cl<=0||cs<=0)continue;F ar=4*len(l.u)*len(l.v);if(libre(p,q))s+=l.i*ar*cl*cs/max(d2,.03f);}
   else if(l.t==1||l.t==5||l.t==4){V q=l.p+V(r.f()-.5f,r.f()-.5f,r.f()-.5f)*.09f;V d=q-p;F d2=dot(d,d);F di=sqrtf(d2);d=d*(1/di);F cs=om?.25f:dot(d,n);if(cs<=0)continue;F k=1;if(l.t==5){k=max(0.f,-dot(d,l.n)*.75f+.25f);}if(l.t==4){F c=max(0.f,-dot(d,l.n));k=powf(c,14);}if(k<=0)continue;if(libre(p,q))s+=l.i*k*cs/max(d2,.05f);}
   else if(l.t==2){V d=nrm(LUNA+V(r.f()-.5f,r.f()-.5f,r.f()-.5f)*.05f);F cs=om?.25f:dot(d,n),c=-dot(d,l.n);if(cs<=0||c<=.02f)continue;F t=dot(l.p-p,l.n)/dot(d,l.n);if(t<=0)continue;V q=p+d*t-l.p;F lu=len(l.u),lv=len(l.v);F a=dot(q,l.u)/(lu*lu),b=dot(q,l.v)/(lv*lv);if(fabsf(a)>.97f||fabsf(b)>.96f)continue;F cx=fmodf((a+1)*lu,lu*2/3.f+1e-5f);if(cx<.035f||fabsf(b)<.03f)continue;V z=p+d*(t-.05f);if(libre(p,z))s+=l.i*cs;}
   else{V d=nrm(LUNA+V(r.f()-.5f,r.f()-.5f,r.f()-.5f)*.12f);F cs=om?.35f:max(0.f,dot(d,n));F t=60;if(cs>0&&traza(p,d,t,true)<0)s+=l.i*cs;}
  }o[l.g]+=s/m;}}
int main(int c,char**v){FILE*f=fopen(v[1],"rb");auto I=[&]{int x;if(fread(&x,4,1,f)!=1)exit(2);return x;};auto R=[&]{F x;if(fread(&x,4,1,f)!=1)exit(2);return x;};auto W=[&]{V q;q.x=R();q.y=R();q.z=R();return q;};
 int n=I();for(int i=0;i<n;i++){Sala s;s.zona=I();s.ext=I();for(auto&q:s.b)q=R();s.nx=I();s.nz=I();s.ax=I();s.az=I();S.push_back(s);}
 n=I();for(int i=0;i<n;i++){Carta q;q.sala=I();q.o=W();q.u=W();q.v=W();q.n=W();q.w=R();q.h=R();q.px=I();q.py=I();q.pw=I();q.ph=I();C.push_back(q);}
 n=I();for(int i=0;i<n;i++){Luz q;q.t=I();q.sala=I();q.g=I();q.i=R();q.p=W();q.u=W();q.v=W();q.n=W();L.push_back(q);}
 n=I();vector<int>ic(n);vector<F>tr(n*9);if(fread(ic.data(),4,n,f)!=(size_t)n||fread(tr.data(),4,n*9,f)!=(size_t)n*9)return 3;
 for(int i=0;i<n;i++){F*q=&tr[i*9];V a(q[0],q[1],q[2]),b(q[3],q[4],q[5]),d(q[6],q[7],q[8]);T.push_back({a,b-a,d-a,ic[i]});}
 bvh();vector<F>D(A*A*3,0),IN(A*A*3,0);
 // 1. directa a resolucion completa
 #pragma omp parallel for schedule(dynamic,1)
 for(int ci=0;ci<(int)C.size();ci++){Carta&q=C[ci];Rng r{uint32_t(ci*7919+13)};for(int y=0;y<q.ph;y++)for(int x=0;x<q.pw;x++){F a=min(max(F(x)/(q.pw-1)*q.w,.02f),q.w-.02f),b=min(max(F(y)/(q.ph-1)*q.h,.02f),q.h-.02f);V p=q.o+q.u*a+q.v*b+q.n*.015f;directa(p,q.n,S[q.sala].zona,3,r,&D[((q.py+y)*A+q.px+x)*3]);}}
 // recoleccion hemisferica: devuelve indirecta (r,g) y apertura (b)
 auto rec=[&](V p,V nn,int zona,int ns,Rng&r,const vector<F>&src,F*o){bool om=dot(nn,nn)<.5f;F s[3]={0,0,0};for(int i=0;i<ns;i++){V d;if(om){F z=1-2*(i+r.f())/ns,fi=2*PI*r.f(),q=sqrtf(max(0.f,1-z*z));d=V(q*cosf(fi),z,q*sinf(fi));}else d=coseno(nn,(i+r.f())/ns,r.f());F t=60;int h=traza(p,d,t,false);
   if(h<0){s[2]+=1;continue;}s[2]+=min(1.f,t/2.6f);const Tri&k=T[h];if(k.c<0){s[0]+=o[3]*.25f;s[1]+=o[4]*.25f;continue;}Carta&q=C[k.c];if(S[q.sala].zona!=zona||dot(d,q.n)>0)continue;V z=p+d*t-q.o;int x=q.px+min(max(int(dot(z,q.u)/q.w*(q.pw-1)+.5f),0),q.pw-1),y=q.py+min(max(int(dot(z,q.v)/q.h*(q.ph-1)+.5f),0),q.ph-1);const F*e=&src[(y*A+x)*3];F al=fabsf(q.n.y)>.5f?(q.n.y>0?.30f:.62f):.52f;s[0]+=e[0]*al;s[1]+=e[1]*al;}
  for(int k=0;k<3;k++)o[k]=s[k]/ns;};
 for(int reb=0;reb<3;reb++){vector<F>SRC(D);for(size_t i=0;i<SRC.size();i++)if(i%3!=2)SRC[i]+=IN[i];vector<F>NU(A*A*3,0);const int P=6;
  #pragma omp parallel for schedule(dynamic,1)
  for(int ci=0;ci<(int)C.size();ci++){Carta&q=C[ci];Rng r{uint32_t(ci*104729+reb*31+7)};int gx=(q.pw-2)/P+2,gy=(q.ph-2)/P+2;vector<F>g(gx*gy*3);for(int y=0;y<gy;y++)for(int x=0;x<gx;x++){F a=min(max(F(min(x*P,q.pw-1))/(q.pw-1)*q.w,.03f),q.w-.03f),b=min(max(F(min(y*P,q.ph-1))/(q.ph-1)*q.h,.03f),q.h-.03f);F o[5];const F*lo=&SRC[((q.py+min(y*P,q.ph-1))*A+q.px+min(x*P,q.pw-1))*3];o[3]=lo[0];o[4]=lo[1];rec(q.o+q.u*a+q.v*b+q.n*.02f,q.n,S[q.sala].zona,reb==2?420:200,r,SRC,o);for(int k=0;k<3;k++)g[(y*gx+x)*3+k]=o[k];}
   for(int y=0;y<q.ph;y++)for(int x=0;x<q.pw;x++){int x0=min(x/P,gx-2),y0=min(y/P,gy-2);F xa=x0*P,xb=min((x0+1)*P,q.pw-1),ya=y0*P,yb=min((y0+1)*P,q.ph-1);F fx=min(1.f,(x-xa)/max(1.f,xb-xa)),fy=min(1.f,(y-ya)/max(1.f,yb-ya));for(int k=0;k<3;k++){auto G=[&](int i,int j){return g[(j*gx+i)*3+k];};NU[((q.py+y)*A+q.px+x)*3+k]=(G(x0,y0)*(1-fx)+G(x0+1,y0)*fx)*(1-fy)+(G(x0,y0+1)*(1-fx)+G(x0+1,y0+1)*fx)*fy;}}}
  IN.swap(NU);}
 vector<F>FI(A*A*3);for(size_t i=0;i<FI.size();i++)FI[i]=i%3==2?IN[i]*IN[i]:D[i]+IN[i];
 // suavizado leve dentro de cada carta
 {vector<F>B(FI);
 #pragma omp parallel for schedule(dynamic,1)
 for(int ci=0;ci<(int)C.size();ci++){Carta&q=C[ci];for(int y=0;y<q.ph;y++)for(int x=0;x<q.pw;x++)for(int k=0;k<3;k++){F s=0,w=0;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){int a=x+i,b=y+j;if(a<0||b<0||a>=q.pw||b>=q.ph)continue;F g=(i?1:2)*(j?1:2);s+=B[((q.py+b)*A+q.px+a)*3+k]*g;w+=g;}FI[((q.py+y)*A+q.px+x)*3+k]=s/w;}}}
 auto cod=[&](F x){return (uint8_t)min(255.f,max(0.f,sqrtf(max(0.f,x)/4)*255+.5f));};
 vector<uint8_t>O(A*A*3,0);for(int ci=0;ci<(int)C.size();ci++){Carta&q=C[ci];for(int y=-1;y<=q.ph;y++)for(int x=-1;x<=q.pw;x++){int a=min(max(x,0),q.pw-1),b=min(max(y,0),q.ph-1);int X=q.px+x,Y=q.py+y;if(X<0||Y<0||X>=A||Y>=A)continue;for(int k=0;k<3;k++)O[(Y*A+X)*3+k]=cod(FI[((q.py+b)*A+q.px+a)*3+k]);}}
 FILE*g=fopen(v[2],"wb");fwrite(O.data(),1,O.size(),g);fclose(g);
 // 2. volumen
 vector<F>VO(VX*VY*VZ*3,0);
 #pragma omp parallel for schedule(dynamic,1)
 for(int si=0;si<(int)S.size();si++){Sala&s=S[si];Rng r{uint32_t(si*6151+3)};for(int k=0;k<4;k++)for(int j=0;j<s.nz;j++)for(int i=0;i<s.nx;i++){V p(s.b[0]+(i+.5f)/s.nx*(s.b[3]-s.b[0]),s.b[1]+(k+.5f)/4*(s.b[4]-s.b[1]),s.b[2]+(j+.5f)/s.nz*(s.b[5]-s.b[2]));p.x=min(max(p.x,s.b[0]+.2f),s.b[3]-.2f);p.z=min(max(p.z,s.b[2]+.2f),s.b[5]-.2f);F o[5]={0,0,0,0,0},d[2]={0,0};directa(p,V(0,0,0),s.zona,3,r,d);o[3]=d[0];o[4]=d[1];rec(p,V(0,0,0),s.zona,160,r,FI,o);F*q=&VO[(((k+1)*VZ+s.az+j)*VX+s.ax+i)*3];q[0]=d[0]*1.6f+o[0];q[1]=d[1]*1.6f+o[1];q[2]=s.ext?o[2]:o[2]*o[2];}
  // borde replicado
  auto at=[&](int i,int k,int j){return &VO[((k*VZ+s.az+j)*VX+s.ax+i)*3];};for(int k=1;k<=4;k++)for(int j=-1;j<=s.nz;j++)for(int i=-1;i<=s.nx;i++){int a=min(max(i,0),s.nx-1),b=min(max(j,0),s.nz-1);if(a!=i||b!=j)memcpy(at(i,k,j),at(a,k,b),12);}
  for(int j=-1;j<=s.nz;j++)for(int i=-1;i<=s.nx;i++){memcpy(at(i,0,j),at(i,1,j),12);memcpy(at(i,5,j),at(i,4,j),12);}}
 vector<uint8_t>Q(VO.size());for(size_t i=0;i<Q.size();i++)Q[i]=cod(VO[i]);g=fopen(v[3],"wb");fwrite(Q.data(),1,Q.size(),g);fclose(g);printf("horneado: %zu tris, %zu cartas, %zu luces\n",T.size(),C.size(),L.size());}
