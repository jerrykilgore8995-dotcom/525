// Inverse Jiles-Atherton, Holters/DAFx 2016 eqs 9,14 and B=mu0(H+M).
// Fixed B increment RK4, for material characterization (not runtime audio).
#include <cmath>
#include <algorithm>
constexpr double mu=1.2566370614359173e-6;
double dhdb(double b,double h,int dir,const double*p){
 double ms=p[0],a=p[1],k=p[2],c=p[3],alpha=p[4];
 double M=b/mu-h,x=(h+alpha*M)/a,L,D;
 if(std::abs(x)<.05){double x2=x*x; L=x*(1./3-x2/45+2*x2*x2/945);D=1./3-x2/15+2*x2*x2/189;}
 else {double th=std::tanh(x);L=1/th-1/x;D=1/(x*x)-1/(th*th)+1;}
 double diff=ms*L-M;
 double irr=0;
 if(diff*dir>0){
  double den=(1-c)*k-alpha*std::abs(diff);
  if(!(den>0))return NAN;
  irr=(1-c)*std::abs(diff)/den;
 }
 double rev=c*ms/a*D,den=1-alpha*rev;
 if(!(den>0))return NAN;
 double s=(irr+rev)/den;
 return 1/(mu*(1+s));
}
double advance(double b,double h,double db,const double*p){
 int d=db>0?1:-1;
 double k1=dhdb(b,h,d,p),k2=dhdb(b+db/2,h+db*k1/2,d,p);
 double k3=dhdb(b+db/2,h+db*k2/2,d,p),k4=dhdb(b+db,h+db*k3,d,p);
 return h+db*(k1+2*k2+2*k3+k4)/6;
}
extern "C" int ja_loop(const double*p,double A,int n,int cycles,double *out){
 double h=0,db=2*A/n;
 // Start demagnetized, raise to peak, solve repeated symmetric minor loops.
 for(int t=0;t<n/2;t++){h=advance(t*db,h,db,p);if(!std::isfinite(h))return 1;}
 if(n%2)return 2;
 for(int j=0;j<cycles;j++){
  for(int t=0;t<=n;t++){if(j==cycles-1)out[n-t+n+1]=h;if(t<n){h=advance(A-t*db,h,-db,p);if(!std::isfinite(h))return 1;}}
  for(int t=0;t<=n;t++){if(j==cycles-1)out[t]=h;if(t<n){h=advance(-A+t*db,h,db,p);if(!std::isfinite(h))return 1;}}
 }
 return 0;
}
extern "C" double ja_step(double B,double H,double dB,const double*p){return advance(B,H,dB,p);}
// Periodic B sequence, state carried from cycle to cycle. No artificial
// static harmonic generator; integrates the same irreversible JA law.
extern "C" int ja_wave(const double*p,const double*b,int n,int cycles,double*out){
 double h=0;
 // Initial field from demagnetized origin follows actual input flux.
 int ninit=200;for(int i=0;i<ninit;i++){h=advance(b[0]*i/ninit,h,b[0]/ninit,p);if(!std::isfinite(h))return 1;}
 for(int j=0;j<cycles;j++){
  for(int i=0;i<n;i++){
   if(j==cycles-1)out[i]=h;
   double db=b[(i+1)%n]-b[i];
   if(db!=0)h=advance(b[i],h,db,p);
   if(!std::isfinite(h))return 1;
  }
 }
 return 0;
}
