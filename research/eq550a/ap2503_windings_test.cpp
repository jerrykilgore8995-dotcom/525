#include "ap2503_windings.hpp"
extern "C" int winding_stream(const double* in,int n,double fs,double rs,double rl,double* out,double* b,int* iterations) {
 try{
    ap2503::Windings t(fs,rs,rl);
    for(int i=0;i<n;++i){auto r=t.step(in[i]);out[i]=r.output_V;b[i]=r.B_T;iterations[i]=r.iterations;}
    return 0;
 }catch(...){return 1;}
}
