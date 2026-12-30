#pragma once
#include "netparser.hpp"
#include "op_seed.hpp"
#include <iostream>
#include "../ap2503_state.hpp"
#include <numeric>
#include <limits>
#include <chrono>
#include <set>
namespace circuit550 {
using Vec=std::vector<double>;
struct Port {
 std::array<int,4> n{};std::array<double,4> k{};int sz=0;
 Port()=default;
 Port(std::initializer_list<int> z){int j=0;for(int a:z)add(a,j++==0?1:-1);}
 explicit Port(const std::vector<int>& z){for(size_t j=0;j<z.size();++j)add(z[j],(j==0||j==3)?1.:-1.);}
 void add(int a,double b){if(a==-1)return;for(int j=0;j<sz;++j)if(n[j]==a){k[j]+=b;return;}n[sz]=a;k[sz++]=b;}
 double voltage(const Vec& x,const std::array<double,4>& f)const{double v=0;for(int j=0;j<sz;++j)v+=k[j]*(n[j]>=0?x[n[j]]:f[-n[j]-1]);return v;}
 double unknown(const Vec& x)const{double v=0;for(int j=0;j<sz;++j)if(n[j]>=0)v+=k[j]*x[n[j]];return v;}
 double fixed(const std::array<double,4>& f)const{double v=0;for(int j=0;j<sz;++j)if(n[j]<0)v+=k[j]*f[-n[j]-1];return v;}
 void emit(Vec& r,double i)const{for(int j=0;j<sz;++j)if(n[j]>=0)r[n[j]]+=k[j]*i;}
 void remap(const std::vector<int>& perm){for(int j=0;j<sz;++j)if(n[j]>=0)n[j]=perm[n[j]];}
};
struct History{double old=0,older=0;void push(double v){older=old;old=v;}void reset(){older=old;}};
struct Lin{char type;Port p;double val=0,g=0;History h;};
struct Di{Port p;Junction d;History q;};
struct Bip{Port be,bc;Bjt q;History qe,qc;};
struct Poly{Port p;std::array<double,8> c{};History q;
 J charge(double v)const{double y=c[7],d=0;for(int i=6;i>=0;--i){d=d*v+y;y=y*v+c[i];}return {y,d,0};}
};
struct Sparse {
 int n=0;std::vector<int> pos;std::vector<std::vector<std::pair<int,int>>> upper;
 struct E{int i,ik;std::vector<std::pair<int,int>> pairs;};
 std::vector<std::vector<E>> steps;std::vector<int> diag;Vec v;std::vector<int> perm;
 static void graphPort(std::vector<std::set<int>>& g,const Port& p,const Port& q){
   for(int i=0;i<p.sz;++i)for(int j=0;j<q.sz;++j)if(p.n[i]>=0&&q.n[j]>=0&&p.n[i]!=q.n[j]){g[p.n[i]].insert(q.n[j]);g[q.n[j]].insert(p.n[i]);}
 }
 void init(std::vector<std::set<int>> g){
   n=int(g.size());perm.assign(n,-1);std::vector<std::set<int>> fill=g;
   // Symmetric minimum degree ordering; all conductance branches stamped
   // nodally, no ideal source rows requiring MNA pivoting.
   for(int k=0;k<n;++k){int pick=-1,degree=n+1;for(int i=0;i<n;++i)if(perm[i]<0&&int(g[i].size())<degree){pick=i;degree=int(g[i].size());}
     perm[pick]=k;auto neighbors=g[pick];for(int a:neighbors){g[a].erase(pick);for(int b:neighbors)if(a!=b){g[a].insert(b);fill[a].insert(b);fill[b].insert(a);}}g[pick].clear();
   }
   pos.assign(n*n,-1);upper.resize(n);steps.resize(n);diag.resize(n);
   int idx=0;for(int i=0;i<n;++i)diag[perm[i]]=pos[perm[i]*n+perm[i]]=idx++;
   for(int i=0;i<n;++i)for(int j:fill[i])pos[perm[i]*n+perm[j]]=idx++;
   v.resize(idx);
   for(int k=0;k<n;++k){for(int j=k+1;j<n;++j)if(pos[k*n+j]>=0)upper[k].push_back({j,pos[k*n+j]});
    for(int i=k+1;i<n;++i)if(pos[i*n+k]>=0){E e{i,pos[i*n+k],{}};for(auto [j,kj]:upper[k]){int ij=pos[i*n+j];if(ij<0)throw std::runtime_error("symbolic fill");e.pairs.push_back({ij,kj});}steps[k].push_back(std::move(e));}}
 }
 void stamp(Vec& m,const Port&p,const Port&q,double g)const{
   for(int i=0;i<p.sz;++i)if(p.n[i]>=0)for(int j=0;j<q.sz;++j)if(q.n[j]>=0)m[pos[p.n[i]*n+q.n[j]]]+=g*p.k[i]*q.k[j];
 }
 bool solve(Vec& a,Vec& b)const{
   for(int k=0;k<n;++k){double d=a[diag[k]];if(!std::isfinite(d)||std::abs(d)<1e-18)return false;double inv=1/d;
     for(auto& e:steps[k]){double r=a[e.ik]*inv;b[e.i]-=r*b[k];for(auto [ij,kj]:e.pairs)a[ij]-=r*a[kj];}
   }
   for(int k=n-1;k>=0;--k){double s=b[k];for(auto [j,kj]:upper[k])s-=a[kj]*b[j];b[k]=s/a[diag[k]];if(!std::isfinite(b[k]))return false;}return true;
 }
};
class Circuit {
 Net net;
 Sparse mat;
 std::vector<Lin> lin;
 std::vector<Di> di;
 std::vector<Bip> bj;
 std::vector<Poly> poly;
 Port mag;
 ap2503::Core core;
 Vec x,base,aa,rhs,linearRhs,previousX,acceptedX;
 std::array<Vec,4> fixedRhs;std::vector<Lin*> activeLin;
 std::array<double,4> fixed{};
 double dt=0,alpha=1,prev=0,prevprev=0;
 int out=0,drive=0,iterations=0;
 double sampleRate;
 bool warm=false;
 void coefficients(double h,bool bdf){
   dt=h;alpha=bdf?1.5:1.;prev=bdf?-2.:-1.;prevprev=bdf?.5:0.;
   base.assign(mat.v.size(),0.);
   for(auto& l:lin){l.g=l.type=='r'?1/l.val:l.type=='c'?alpha*l.val/dt:dt/(alpha*l.val);mat.stamp(base,l.p,l.p,l.g);}
   // SPICE-like numerical gmin on all nodes for singular disconnected contacts.
   for(int i:mat.diag)base[i]+=1e-12;
   for(auto& r:fixedRhs)r.assign(mat.n,0.);
   for(const auto& l:lin)for(int j=0;j<l.p.sz;++j)if(l.p.n[j]<0)l.p.emit(fixedRhs[-l.p.n[j]-1],-l.g*l.p.k[j]);
 }
 void histReset(){for(auto& l:lin)l.h.reset();for(auto& d:di)d.q.reset();for(auto& b:bj){b.qe.reset();b.qc.reset();}for(auto& p:poly)p.q.reset();}
 double qhist(const History& h)const{return (prev*h.old+prevprev*h.older)/dt;}
 void stamp1(const Port& p,J i){
   mat.stamp(aa,p,p,i.a);
   p.emit(rhs,-i.v+i.a*p.unknown(x));
 }
 void stamp2(const Port& p,const Port& q,J i){
   mat.stamp(aa,p,p,i.a);mat.stamp(aa,p,q,i.b);
   p.emit(rhs,-i.v+i.a*p.unknown(x)+i.b*q.unknown(x));
 }
 bool run(double input,double rail,int limit){
   fixed={0.,input,rail,-rail};
   // The fixed node voltages are independent sources. Aggregate their linear
   // conductance terms once; this is algebraically identical to every stamp.
   for(int j=0;j<mat.n;++j)linearRhs[j]=input*fixedRhs[1][j]+rail*(fixedRhs[2][j]-fixedRhs[3][j]);
   for(const auto* lp:activeLin){const auto& l=*lp;
     double hist=l.type=='c'?l.val*qhist(l.h):-(prev*l.h.old+prevprev*l.h.older)/alpha;
     l.p.emit(linearRhs,-hist);
   }
   bool ok=false;
   for(iterations=0;iterations<limit;++iterations){
     aa=base;rhs=linearRhs;
     for(const auto& d:di){J v(d.p.voltage(x,fixed),1,0);J i=d.d.current(v);J q=d.d.charge(v,i);stamp1(d.p,i+(alpha/dt)*q+qhist(d.q));}
     for(const auto& b:bj){
       auto q=b.q.evaluate(b.be.voltage(x,fixed),b.bc.voltage(x,fixed));
       stamp2(b.be,b.bc,q.iBE+alpha/dt*q.qBE+qhist(b.qe));
       J i=q.iBC+alpha/dt*q.qBC+qhist(b.qc);stamp2(b.bc,b.be,J(i.v,i.b,i.a));
     }
     for(const auto& p:poly)stamp1(p.p,alpha/dt*p.charge(p.p.voltage(x,fixed))+qhist(p.q));
     double vc=mag.voltage(x,fixed);
     ap2503::Core::Result r;
     try{r=core.trial_voltage(vc,dt);}catch(...){std::cerr<<"core domain: "<<vc<<" B "<<core.committed.flux<<" iter "<<iterations<<"\n";return false;}
     stamp1(mag,J(r.magnetizing_A,r.dIdB/r.dVdB));
     if(!mat.solve(aa,rhs)){std::cerr<<"singular matrix iter "<<iterations<<"\n";return false;}
     double corr=0.,maxpn=0.;
     for(int i=0;i<mat.n;++i)corr=std::max(corr,std::abs(rhs[i]-x[i]));
     for(const auto& b:bj){maxpn=std::max(maxpn,std::abs(b.be.unknown(rhs)-b.be.unknown(x)));maxpn=std::max(maxpn,std::abs(b.bc.unknown(rhs)-b.bc.unknown(x)));}
     for(const auto& d:di)maxpn=std::max(maxpn,std::abs(d.p.unknown(rhs)-d.p.unknown(x)));
     double scale=maxpn>.12?.12/maxpn:1.;
     if(iterations>10&&corr>1e-7)scale=std::min(scale,.5);
     // Stay inside accepted measured material-law validity domain.
     auto c=core.companion(dt);
     double dv=mag.unknown(rhs)-mag.unknown(x),B=core.committed.flux+(vc/(ap2503::turns*ap2503::area)-c.value)/c.slope;
     double db=dv/(ap2503::turns*ap2503::area*c.slope);
     if(std::abs(B+scale*db)>1.94&&db!=0){double s=(std::copysign(1.94,db)-B)/db;scale=std::min(scale,std::max(0.,.95*s));}
     for(int i=0;i<mat.n;++i)x[i]+=scale*(rhs[i]-x[i]);
     if(corr<1e-7){ok=true;break;}
   }
   if(!ok)return false;
   for(auto* lp:activeLin){auto& l=*lp;double v=l.p.voltage(x,fixed);if(l.type=='c')l.h.push(v);else l.h.push(l.g*v-(prev*l.h.old+prevprev*l.h.older)/alpha);}
   for(auto& d:di)d.q.push(d.d.chargeOnly(d.p.voltage(x,fixed)));
   for(auto& b:bj){auto q=b.q.chargesOnly(b.be.voltage(x,fixed),b.bc.voltage(x,fixed));b.qe.push(q[0]);b.qc.push(q[1]);}
   for(auto& p:poly)p.q.push(p.charge(p.p.voltage(x,fixed)).v);
   core.commit(core.trial_voltage(mag.voltage(x,fixed),dt));return true;
 }
 public:
 Circuit(const Circuit&)=delete; Circuit& operator=(const Circuit&)=delete;
 explicit Circuit(double fs,Controls c={}):net(c),sampleRate(fs){
   for(auto& e:net.elements){Port p(e.nodes);if(e.type=='r'||e.type=='c'||e.type=='l')lin.push_back({e.type,p,e.value});
     else if(e.type=='m')mag=p;
     else if(e.type=='d')di.push_back({p,makeDiode(e.card)});
     else if(e.type=='q')bj.push_back({Port{e.nodes[0],e.nodes[1]},Port{e.nodes[0],e.nodes[2]},makeBjt(e.card)});
     else if(e.type=='p')poly.push_back({p,e.poly});
   }
   std::vector<std::set<int>> g(net.count);auto connect=[&](const Port&p,const Port&q){Sparse::graphPort(g,p,q);};
   for(auto& l:lin)connect(l.p,l.p);for(auto& d:di)connect(d.p,d.p);
   for(auto& b:bj){connect(b.be,b.be);connect(b.be,b.bc);connect(b.bc,b.bc);}
   for(auto& p:poly)connect(p.p,p.p);connect(mag,mag);
   mat.init(g);for(auto& l:lin)l.p.remap(mat.perm);for(auto& d:di)d.p.remap(mat.perm);
   for(auto& b:bj){b.be.remap(mat.perm);b.bc.remap(mat.perm);}for(auto& p:poly)p.p.remap(mat.perm);mag.remap(mat.perm);
   for(auto& l:lin)if(l.type!='r')activeLin.push_back(&l);
   out=mat.perm[net.output];drive=mat.perm[net.drive];x.assign(net.count,0.);rhs=x;linearRhs=x;aa=mat.v;
 }
 void prepare(){
   fixed={0.,0.,15.,-15.};
   std::unordered_map<std::string,double> seed;
   for(auto e:opSeed)seed[e.name]=e.v;
   Vec accum(net.count),counts(net.count);
   for(size_t k=0;k<net.names.size();++k){int j=net.map[k];auto it=seed.find(net.names[k]);if(j>=0&&it!=seed.end()){accum[j]+=it->second;counts[j]++;}}
   for(int j=0;j<net.count;++j)if(counts[j])x[mat.perm[j]]=accum[j]/counts[j];
   for(auto [a,b]:net.seedAliases){int ai=net.map[a],bi=net.map[b];if(ai>=0)x[mat.perm[ai]]=bi>=0?x[mat.perm[bi]]:fixed[-bi-1];}
   double lo=-1.9,hi=1.9;
   for(int k=0;k<80;++k){double mid=.5*(lo+hi);if(core.trial(mid,1e8).magnetizing_A<primarySeed)lo=mid;else hi=mid;}
   core.commit(core.trial(.5*(lo+hi),1e8));core.committed.previous_flux=core.committed.flux;core.committed.previous_dt=0.;core.committed.relax.fill(0.);
   int inductor=0;
   for(auto& l:lin){double v=l.p.voltage(x,fixed);if(l.type=='c')l.h.old=l.h.older=v;else if(l.type=='l')l.h.old=l.h.older=inductor++==0?primarySeed:0.;}
   for(auto& d:di){J v(d.p.voltage(x,fixed));d.q.old=d.q.older=d.d.charge(v,d.d.current(v)).v;}
   for(auto& b:bj){auto q=b.q.evaluate(b.be.voltage(x,fixed),b.bc.voltage(x,fixed));b.qe.old=b.qe.older=q.qBE.v;b.qc.old=b.qc.older=q.qBC.v;}
   for(auto& p:poly)p.q.old=p.q.older=p.charge(p.p.voltage(x,fixed)).v;
   coefficients(.001,false);
   for(int k=0;k<200;++k)if(!run(0,15.,160))throw std::runtime_error("seeded startup failed "+std::to_string(k));
   coefficients(.001,true);
   for(int k=0;k<500;++k)if(!run(0,15.,100))throw std::runtime_error("settle failed "+std::to_string(k));
   histReset();coefficients(1/sampleRate,false);
   if(!run(0,15,100))throw std::runtime_error("audio step init failed");
   coefficients(1/sampleRate,true);warm=true; previousX=x;acceptedX=x;
 }
 double step(double v){if(!warm)throw std::runtime_error("not prepared");for(int i=0;i<mat.n;++i)x[i]=2*acceptedX[i]-previousX[i];if(!run(v,15.,32)){x=acceptedX;if(!run(v,15.,120))throw std::runtime_error("audio solve failed");}previousX.swap(acceptedX);acceptedX=x;return x[out];}
 double driveV()const{return x[drive];}
 double flux()const{return core.committed.flux;}
 int lastIterations()const{return iterations+1;}
 int nodeCount()const{return mat.n;}
 int matrixEntries()const{return int(mat.v.size());}
 int transistorCount()const{return int(bj.size());}
 int diodeCount()const{return int(di.size());}
};
}
