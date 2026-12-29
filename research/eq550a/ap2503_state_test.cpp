#include "ap2503_state.hpp"
#include <vector>
extern "C" int stream_core(const double* B,int n,double dt,int cycles,double* h,double* amps,double* volts) {
 try{
    ap2503::Core c;
    for(int q=0;q<cycles;++q)for(int i=0;i<n;++i){
        auto p=c.trial(B[i],dt);
        // Verify repeated implicit trial does not advance state.
        auto check=c.trial(B[i],dt);
        if(check.magnetizing_A!=p.magnetizing_A)return 2;
        c.commit(p);
        if(q==cycles-1){h[i]=p.field_A_m;amps[i]=p.magnetizing_A;volts[i]=p.core_V;}
    }
    return 0;
 }catch(...){return 1;}
}
