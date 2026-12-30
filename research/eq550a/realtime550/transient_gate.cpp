#include "solver.hpp"
#include <iostream>
#include <iomanip>
// high-frequency multitone, 100us gated attack, abrupt burst, and isolated pulse.
int main(){
 const double fs=176400.;constexpr double pi=3.141592653589793;
 int fail=0;for(int mode=0;mode<3;++mode){
 try{
 circuit550::Controls c;if(mode==1)c.hi=11,c.hf=4;if(mode==2)c.filter=true;
 circuit550::Circuit eq(fs,c);eq.prepare();
 double peak=0;int maxit=0;double sum=0;int count=static_cast<int>(.07*fs);
 for(int n=0;n<count;++n){
 double t=n/fs, v=0;
 if(t>.005&&t<.020){double env=std::min(1.,(t-.005)/.0001);v=env*2.0*(.7*std::sin(2*pi*5000*t)+.3*std::sin(2*pi*10000*t));}
 if(t>.030&&t<.045){v=2.*std::sin(2*pi*10000*t);}
 if(n==int(.055*fs))v=2.;
 double y=eq.step(v);if(!std::isfinite(y))return 2;peak=std::max(peak,std::abs(y));maxit=std::max(maxit,eq.lastIterations());sum+=eq.lastIterations();
 }
 std::cout<<"mode "<<mode<<" PASS peak V "<<peak<<" max Newton "<<maxit<<" mean Newton "<<sum/count<<"\n";
 }catch(const std::exception&e){std::cout<<"mode "<<mode<<" FAIL "<<e.what()<<"\n";++fail;}
 }
 return fail?1:0;
}
