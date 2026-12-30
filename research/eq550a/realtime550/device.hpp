#pragma once
#include <cmath>
#include <algorithm>
#include <array>
#include <unordered_map>
#include <string>
namespace circuit550 {
// Two independent junction-voltage derivatives; propagation is exact.
struct J {
 double v=0,a=0,b=0;
 J()=default; J(double v0,double a0=0,double b0=0):v(v0),a(a0),b(b0){}
};
inline J operator+(J x,J y){return {x.v+y.v,x.a+y.a,x.b+y.b};}
inline J operator-(J x,J y){return {x.v-y.v,x.a-y.a,x.b-y.b};}
inline J operator-(J x){return {-x.v,-x.a,-x.b};}
inline J operator*(J x,J y){return {x.v*y.v,x.a*y.v+x.v*y.a,x.b*y.v+x.v*y.b};}
inline J operator/(J x,J y){double r=1/y.v, v=x.v*r;return {v,(x.a-v*y.a)*r,(x.b-v*y.b)*r};}
inline double expScalar(double x){return x>40?std::exp(40.)*(1+x-40):std::exp(x);}
inline J limexp(J x){if(x.v>40){double e=std::exp(40.);return {e*(1+x.v-40),e*x.a,e*x.b};}double e=std::exp(x.v);return {e,e*x.a,e*x.b};}
inline J power(J x,double p){double v=std::pow(x.v,p),d=p*v/x.v;return {v,d*x.a,d*x.b};}
inline J root(J x){if(x.v<1e-20)return J(1e-10);double v=std::sqrt(x.v);return {v,x.a/(2*v),x.b/(2*v)};}
inline J floorj(J x,double a){return x.v>a?x:J(a);}
struct Card {
 std::unordered_map<std::string,double> p;
 bool pnp=false,diode=false;
 double get(const std::string& s,double d=0)const{auto i=p.find(s);return i==p.end()?d:i->second;}
};
// Voltage-dependent depletion charge; all invariant material constants
// cached at construction. Same SPICE equation at every junction voltage.
struct ChargeLaw{
 double c=0,phi=1,m=.5,fc=.5,vf=0,cscale=0,qf=0,cf=0,sl=0;
 void setup(double C,double P,double M,double F){c=C;phi=P;m=M;fc=F;vf=fc*phi;cscale=c*phi/(1-m);double f=1-fc;qf=cscale*(1-std::pow(f,1-m));cf=c*std::pow(f,-m);sl=cf*m/(phi*f);}
 J eval(J v)const{
   if(c==0)return {};
   if(v.v<vf)return cscale*(1-power(1-v/phi,1-m));
   J d=v-vf;return qf+cf*d+.5*sl*d*d;
 }
 double scalar(double v)const{
   if(c==0)return 0.;
   if(v<vf)return cscale*(1-std::pow(1-v/phi,1-m));
   double d=v-vf;return qf+cf*d+.5*sl*d*d;
 }
};
struct Junction {
 ChargeLaw depletion;
 double Is=0,n=1,c=0,phi=1,m=.5,fc=.5,tt=0,bv=0,ibv=0,ikf=0,vt=.02569258;
 J current(J v)const{
   J i=Is*(limexp(v/(n*vt))-1);
   if(ikf>0 && i.v>0) i=2*i/(1+root(1+4*i/ikf));
   if(bv>0&&v.v< -bv)i=i-ibv*(limexp((-v-bv)/(n*vt))-1);
   return i;
 }
 J charge(J v,J i)const{return depletion.eval(v)+tt*i;}
 double chargeOnly(double v)const{
   double i=Is*(expScalar(v/(n*vt))-1.);
   if(ikf>0&&i>0)i=2*i/(1+std::sqrt(std::max(1e-20,1+4*i/ikf)));
   if(bv>0&&v< -bv)i-=ibv*(expScalar((-v-bv)/(n*vt))-1.);
   return depletion.scalar(v)+tt*i;
 }
};
struct Bjt {
 ChargeLaw beCharge,bcCharge;
 double sign=1,Is=1e-16,bf=100,br=1,nf=1,nr=1,ise=0,isc=0,ne=1.5,nc=2,vaf=0,var=0,ikf=0,ikr=0,tf=0,tr=0,xtf=0,vtf=0,itf=0,cje=0,cjc=0,vje=.75,vjc=.75,mje=.33,mjc=.33,fc=.5,vt=.02569258;
 struct Calc{J iBE,iBC,qBE,qBC;};
 Calc evaluate(double x,double y)const{
  J vbe(sign*x,sign,0),vbc(sign*y,0,sign);
  J ibe=Is*(limexp(vbe/(nf*vt))-1),ibc=Is*(limexp(vbc/(nr*vt))-1);
  J iBE=ibe/bf;if(ise!=0.)iBE=iBE+ise*(limexp(vbe/(ne*vt))-1);
  J iBC=ibc/br;if(isc!=0.)iBC=iBC+isc*(limexp(vbc/(nc*vt))-1);
  J denominator=1;
  if(vaf>0)denominator=denominator-vbc/vaf;
  if(var>0)denominator=denominator-vbe/var;
  J q1=1/floorj(denominator,1e-7),q2=0;
  if(ikf>0)q2=q2+ibe/ikf;
  if(ikr>0)q2=q2+ibc/ikr;
  J qb=q1*(1+root(1+4*q2))*.5;
  J transport=(ibe-ibc)/qb;
  J tfFactor=1;
  if(xtf!=0&&ibe.v>0){
      J x0=xtf;
      if(vtf>0)x0=x0*limexp(vbc/(1.44*vtf));
      if(itf>0){J r=ibe/(ibe+itf);x0=x0*r*r;}
      tfFactor=tfFactor+x0;
  }
  J qbe=beCharge.eval(vbe)+tf*tfFactor*ibe/qb;
  J qbc=bcCharge.eval(vbc)+tr*ibc;
  return {sign*(iBE+transport),sign*(iBC-transport),sign*qbe,sign*qbc};
 }
 // Scalar history commit avoids calculating derivatives never used on this
 // pass. Same branch equations, charge and temperature/card parameters.
 std::array<double,2> chargesOnly(double x,double y)const{
   double vbe=sign*x,vbc=sign*y;
   double ibe=Is*(expScalar(vbe/(nf*vt))-1.),ibc=Is*(expScalar(vbc/(nr*vt))-1.);
   double denominator=1.;if(vaf>0)denominator-=vbc/vaf;if(var>0)denominator-=vbe/var;
   double q1=1/std::max(denominator,1e-7),q2=0.;
   if(ikf>0)q2+=ibe/ikf;if(ikr>0)q2+=ibc/ikr;
   double qb=q1*(1+std::sqrt(std::max(1e-20,1+4*q2)))*.5,tfFactor=1.;
   if(xtf!=0.&&ibe>0.){double x0=xtf;if(vtf>0)x0*=expScalar(vbc/(1.44*vtf));if(itf>0){double r=ibe/(ibe+itf);x0*=r*r;}tfFactor+=x0;}
   return {sign*(beCharge.scalar(vbe)+tf*tfFactor*ibe/qb),sign*(bcCharge.scalar(vbc)+tr*ibc)};
 }

};
inline double satTemp(double is,double xti,double eg,double T=298.15,double T0=300.15){
 constexpr double k=8.617333262145e-5;
 return is*std::pow(T/T0,xti)*std::exp(eg/k*(1/T0-1/T));
}
inline Bjt makeBjt(const Card& c){
 Bjt q;auto g=[&](const char* k,double d=0){return c.get(k,d);};
 q.sign=c.pnp?-1:1;q.Is=satTemp(g("is",1e-16),g("xti",3),g("eg",1.11));
 double bfTemp=std::pow(298.15/300.15,g("xtb"));q.bf=g("bf",100)*bfTemp;q.br=g("br",1)*bfTemp;
 q.nf=g("nf",1);q.nr=g("nr",1);q.ne=g("ne",1.5);q.nc=g("nc",2);
 q.ise=satTemp(g("ise"),g("xti",3)/q.ne,g("eg",1.11)/q.ne)/bfTemp;
 q.isc=satTemp(g("isc"),g("xti",3)/q.nc,g("eg",1.11)/q.nc)/bfTemp;
 q.vaf=g("vaf");q.var=g("var");q.ikf=g("ikf");q.ikr=g("ikr");q.tf=g("tf");q.tr=g("tr");q.xtf=g("xtf");q.vtf=g("vtf");q.itf=g("itf");
 q.cje=g("cje");q.cjc=g("cjc");q.vje=g("vje",.75);q.vjc=g("vjc",.75);q.mje=g("mje",.33);q.mjc=g("mjc",.33);q.fc=g("fc",.5);q.beCharge.setup(q.cje,q.vje,q.mje,q.fc);q.bcCharge.setup(q.cjc,q.vjc,q.mjc,q.fc);return q;
}
inline Junction makeDiode(const Card& c){
 Junction d;auto g=[&](const char* k,double def=0){return c.get(k,def);};
 d.Is=satTemp(g("is",1e-14),g("xti",3),g("eg",1.11));d.n=g("n",1);d.c=g("cjo");d.phi=g("vj",1);d.m=g("m",.5);d.fc=g("fc",.5);d.tt=g("tt");d.bv=g("bv");d.ibv=g("ibv",1e-3);d.ikf=g("ikf");d.depletion.setup(d.c,d.phi,d.m,d.fc);return d;
}
}
