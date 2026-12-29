// Pointwise reversible and inverse stop field on a symmetric periodic path.
// Exact rate-independent stop evolution (clipped state increment); arbitrary
// reversal accepted. Periodic initial condition solved by repeated cycles.
#include <algorithm>
#include <cmath>
#include <vector>
extern "C" void stopfield(const double* b,int n,const double* r,const double* w,int nr,
 const double* k,const double* ks,int nk,const double* s,const double* sw,int ns,
 const double* g,const double* gw,int ng,double* h) {
  std::vector<double> z(nr,0.); for (int j=0;j<nr;++j) z[j]=std::clamp(b[n-1],-r[j],r[j]);
  auto interp=[](double x,const double* xx,const double* yy,int len) {
    if(x<=xx[0]) return yy[0];
    for(int i=1;i<len;++i) if(x<xx[i])return yy[i-1]+(yy[i]-yy[i-1])*(x-xx[i-1])/(xx[i]-xx[i-1]);
    return yy[len-1];};
  double prev=b[n-1];
  for(int cycle=0;cycle<3;++cycle) {
    for(int i=0;i<n;++i){
      double d=b[i]-prev;prev=b[i];double state=0.;
      for(int j=0;j<nr;++j){
        z[j]=std::clamp(z[j]+d,-r[j],r[j]);state+=w[j]*z[j];
      }
      if(cycle!=2)continue;
      double a=std::abs(b[i]), rev=0.;
      for(int j=0;j<nk-1;++j)rev+=ks[j]*std::clamp(a-k[j],0.,k[j+1]-k[j]);
      rev+=ks[nk-2]*std::max(a-k[nk-1],0.);
      for(int j=0;j<ns;++j)rev+=sw[j]*s[j]*std::tanh(a/s[j]);
      h[i]=std::copysign(rev,b[i])+interp(a,g,gw,ng)*state;
    }
  }
}
