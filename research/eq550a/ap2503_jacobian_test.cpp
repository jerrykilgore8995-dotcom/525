#include "ap2503_state.hpp"
#include <cmath>
#include <iostream>
#include <algorithm>
int main(){
 ap2503::Core c;
 double max_error=0.,max_V_error=0.,minG=1e100;
 int valid=0;int count=10000;
 constexpr double pi=3.14159265358979323846,dt=1./176400.;
 for(int j=0;j<count;++j){
  double B=.035*std::sin(j*2*pi*137.*dt)+.006*std::sin(j*2*pi*1473.*dt+.2);
  auto a=c.trial(B,dt);double voltage=a.core_V, G=a.dIdB/a.dVdB;
  auto b=c.trial_voltage(voltage,dt);
  auto plus=c.trial_voltage(voltage+1e-6,dt),minus=c.trial_voltage(voltage-1e-6,dt);
  double fd=(plus.magnetizing_A-minus.magnetizing_A)/2e-6;
  double err=std::abs(fd-G)/std::max(1e-15,std::abs(G));
  max_error=std::max(max_error,err); max_V_error=std::max(max_V_error,std::abs(b.core_V-voltage));minG=std::min(minG,G);
  if(err<.001)++valid;
  c.commit(a);
 }
 std::cout<<"{\"samples\":"<<count<<",\"gradient_within_0_1pct\":"<<valid<<",\"max_gradient_relative_error\":"<<max_error<<",\"max_voltage_roundtrip_error_V\":"<<max_V_error<<",\"min_incremental_conductance_S\":"<<minG<<"}\n";
 return (valid==count && minG>0.)?0:1;
}
