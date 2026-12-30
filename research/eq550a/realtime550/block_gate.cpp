#include "engine.hpp"
#include <iostream>
#include <iomanip>
#include <fstream>
int main(int argc,char** argv){
 try{
  constexpr double fs=44100.;constexpr int n=512,blocks=16;
  circuit550::Controls c;
  if(argc>1)c.hi=std::stoi(argv[1]);
  circuit550::Engine dsp(fs,c,2);
  float l[n],r[n];float* ch[]={l,r};
  std::vector<double> us;std::ofstream csv("block_audio.csv");csv<<"sample,left,right\n";
  for(int b=0;b<blocks;++b){
   for(int k=0;k<n;++k){double t=(n*b+k)/fs;l[k]=.25118864*std::sin(2*3.141592653589793*1000*t);r[k]=.25118864*std::sin(2*3.141592653589793*5000*t);}
   auto start=std::chrono::steady_clock::now();dsp.process(ch,2,n);
   double time=1e3*std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();us.push_back(time);
   for(int k=0;k<n;++k)csv<<n*b+k<<","<<std::setprecision(12)<<l[k]<<","<<r[k]<<"\n";
   std::cout<<"block "<<b<<": "<<time<<" ms\n";
  }
  std::sort(us.begin(),us.end());double mean=std::accumulate(us.begin(),us.end(),0.)/blocks;
  double budget=1000*n/fs;
  std::cout<<"mean ms "<<mean<<" worst ms "<<us.back()<<" budget ms "<<budget<<" CPU ratio "<<mean/budget<<" latency samples "<<circuit550::Engine::latency<<"\n";
  return us.back()<=budget?0:2;
 }catch(const std::exception& e){std::cerr<<"solver error "<<e.what()<<"\n";return 1;}
}
