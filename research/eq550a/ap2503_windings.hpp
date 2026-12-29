// Actual four-winding companion network: copper DCR, leakage, interwinding
// capacitors, 1:3 series secondary, load/source, and accepted core stamp.
// Linear nodal network eliminated once; only magnetic port solved by Newton.
#pragma once
#include "ap2503_state.hpp"
#include <array>
#include <cmath>
#include <stdexcept>
namespace ap2503 {
class Windings {
 static constexpr int n=9;
 using Vec=std::array<double,n>;
 using Mat=std::array<Vec,n>;
 struct Branch { Vec a{};double value=0.,old=0.,older=0.;bool L=false; };
 std::array<Branch,10> dyn{}; // four leakages, six interwinding capacitors
 Core core;
 Mat inv{};
 Vec z{};
 double dt,source,load;
 bool started=false;
 static constexpr int coreNode=2;
 static Vec incidence(int a,int b=-1,int c=-1){
    Vec v{};if(a>=0)v[a]+=1.;if(b>=0)v[b]-=1.;if(c>=0)v[c]-=1.;return v;
 }
 static double dot(const Vec& a,const Vec& b){double r=0.;for(int j=0;j<n;++j)r+=a[j]*b[j];return r;}
 static void stamp(Mat& m,const Vec& a,double g){for(int i=0;i<n;++i)for(int j=0;j<n;++j)m[i][j]+=g*a[i]*a[j];}
 static Mat inverse(Mat A){
    Mat out{};for(int j=0;j<n;++j)out[j][j]=1.;
    for(int k=0;k<n;++k){
      int p=k;for(int j=k+1;j<n;++j)if(std::abs(A[j][k])>std::abs(A[p][k]))p=j;
      if(std::abs(A[p][k])<1e-18)throw std::runtime_error("singular winding matrix");
      std::swap(A[k],A[p]);std::swap(out[k],out[p]);
      double d=A[k][k];for(int j=0;j<n;++j){A[k][j]/=d;out[k][j]/=d;}
      for(int i=0;i<n;++i)if(i!=k){double s=A[i][k];for(int j=0;j<n;++j){A[i][j]-=s*A[k][j];out[i][j]-=s*out[k][j];}}
    }return out;
 }
 void matrix(bool first){
    Mat A{};stamp(A,incidence(0),1./source);stamp(A,incidence(3),1./load);
    stamp(A,incidence(0,1),1./6.8);
    for(int i=0;i<3;++i)stamp(A,incidence(3+i,6+i),1./6.7);
    double alpha=first?1.:1.5;
    for(auto& b:dyn)stamp(A,b.a,b.L?dt/(alpha*b.value):alpha*b.value/dt);
    inv=inverse(A);for(int i=0;i<n;++i)z[i]=inv[i][coreNode];
 }
 public:
 Windings(double sampleRate,double rs,double rl):dt(1./sampleRate),source(rs),load(rl){
    if(!(sampleRate>0 && rs>0 && rl>0))throw std::domain_error("invalid fixture");
    // Exactly retained leakage per winding and aggregate winding capacitance.
    constexpr double L=.25*(1.-.9999), C=8.1e-9/6.;
    dyn[0]={incidence(1,coreNode),L,0,0,true};
    for(int i=0;i<3;++i){
      int sb=i<2?4+i:-1;
      dyn[1+i]={incidence(6+i,sb,coreNode),L,0,0,true};
      dyn[4+2*i]={incidence(1,6+i),C,0,0,false};
      dyn[5+2*i]={incidence(sb),C,0,0,false};
    }
    matrix(true);
 }
 struct Result { double output_V,core_V,B_T,magnetizing_A;int iterations; };
 Result step(double input){
    if(!std::isfinite(input))throw std::domain_error("nonfinite input");
    Vec rhs{};rhs[0]=input/source;
    for(auto& b:dyn){
      double h;
      if(b.L)h=started?(4.*b.old-b.older)/3.:b.old;
      else h=b.value/dt*(started?(-2.*b.old+.5*b.older):-b.old);
      for(int j=0;j<n;++j)rhs[j]-=b.a[j]*h;
    }
    Vec x0{};for(int j=0;j<n;++j)x0[j]=dot(inv[j],rhs);
    double v=x0[coreNode];Core::Result trial{};
    int it=0;
    // Domain-aware safeguarded scalar solve. Faraday companion bounds
    // enforce the measured material flux domain; no clipped output.
    auto cc=core.companion(dt);
    double lo=turns*area*(cc.value+cc.slope*(-1.95-core.committed.flux));
    double hi=turns*area*(cc.value+cc.slope*(1.95-core.committed.flux));
    v=std::clamp(v,lo+1e-9,hi-1e-9);
    for(;it<30;++it){
      trial=core.trial_voltage(v,dt);
      double err=v+z[coreNode]*trial.magnetizing_A-x0[coreNode];
      if(std::abs(err)<1e-10*(1.+std::abs(v)))break;
      if(err>0)hi=v;else lo=v;
      double next=v-err/(1.+z[coreNode]*trial.dIdB/trial.dVdB);
      if(!(next>lo&&next<hi))next=(lo+hi)*.5;
      v=next;
    }
    if(it==30)throw std::runtime_error("magnetic-port Newton failed");
    Vec x{};for(int j=0;j<n;++j)x[j]=x0[j]-z[j]*trial.magnetizing_A;
    for(auto& b:dyn){
      double value=dot(b.a,x), next;
      if(b.L)next=started?(dt/(1.5*b.value)*value+(4.*b.old-b.older)/3.):b.old+dt/b.value*value;
      else next=value;
      b.older=b.old;b.old=next;
    }
    core.commit(trial);
    if(!started){started=true;matrix(false);}
    return {x[3],v,trial.next.flux,trial.magnetizing_A,it+1};
 }
};
}
