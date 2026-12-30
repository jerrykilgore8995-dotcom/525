#pragma once
#include "solver.hpp"
#include "aa_fir.hpp"
#include <memory>
namespace circuit550 {
// Actual stereo VST-facing DSP path. No audio-rate model reduction.
// +4dBu at -12dBFS sine peak. 4x fixed-rate real-valued circuit.
class Stream {
 static constexpr int taps=641, inN=161;
 std::array<double,inN> in{};
 std::array<double,taps> out{};
 int ip=0,op=0;
 Circuit circuit;
 public:
 static constexpr double voltsPerFS=6.915474267046; // .775*sqrt(2)*10^(16/20)
 static constexpr int latency=160;
 explicit Stream(double fs,Controls c):circuit(fs*4,c){circuit.prepare();}
 double step(double input) {
  ip=ip?ip-1:inN-1;in[ip]=input*voltsPerFS;
  double y=0;
  for(int phase=0;phase<4;++phase){
   double v=0;int idx=ip;
   for(int k=phase;k<taps;k+=4){v+=aaTaps[k]*in[idx];if(++idx==inN)idx=0;}
   op=op?op-1:taps-1;out[op]=circuit.step(v*4);
   if(phase==0){idx=op;for(int k=0;k<taps;++k){y+=aaTaps[k]*out[idx];if(++idx==taps)idx=0;}}
  }
  return y/voltsPerFS;
 }
};
class Engine {
 std::array<std::unique_ptr<Stream>,2> channels;
 public:
 explicit Engine(double fs,Controls c,int n=2){for(int i=0;i<n;++i)channels[i]=std::make_unique<Stream>(fs,c);}
 template<typename F> void process(F* const* data,int n,int frames){
  for(int j=0;j<n;++j)for(int k=0;k<frames;++k)data[j][k]=static_cast<F>(channels[j]->step(data[j][k]));
 }
 static constexpr int latency=Stream::latency;
};
}
