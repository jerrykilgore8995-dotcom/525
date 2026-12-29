// Exact accepted inverse-stop law and causal relaxation state for a
// sample-wise implicit circuit solver. No waveshaper, no parameter reduction.
#pragma once
#include "ap2503_coefficients.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <iterator>
#include <stdexcept>
namespace ap2503 {
struct ValueSlope { double value,slope; };
template<size_t N> inline ValueSlope interp(double x,const double (&xx)[N],const double (&yy)[N]){
    if(x<=xx[0])return {yy[0],0.};
    for(size_t i=1;i<N;++i)if(x<xx[i]){
        double d=(yy[i]-yy[i-1])/(xx[i]-xx[i-1]);return {yy[i-1]+d*(x-xx[i-1]),d};
    }
    return {yy[N-1],0.};
}
struct Core {
    struct State {
        double flux=0., previous_flux=0., previous_dt=0.;
        std::array<double,std::size(r)> stop{};
        std::array<double,std::size(t)> relax{};
    };
    struct Result { State next; double magnetizing_A,core_V,field_A_m,dIdB,dVdB; };
    State committed;
    // Cache exact exponential pole coefficients for fixed-rate audio. Cache
    // does not change material history and is valid on rejected trial steps.
    mutable double cached_dt=0.;
    mutable std::array<double,std::size(t)> e{},qgain{};
    void prepare(double dt) const {
        if(dt==cached_dt)return;
        for(size_t i=0;i<std::size(t);++i){
            e[i]=std::exp(-dt/t[i]);qgain[i]=-t[i]*std::expm1(-dt/t[i])/dt;
        }
        cached_dt=dt;
    }
    // BDF2 derivative = a*(B-Bprevious) + offset; first step backward Euler.
    ValueSlope companion(double dt) const {
        if(!(dt>0)||!std::isfinite(dt))throw std::domain_error("invalid timestep");
        if(committed.previous_dt<=0.)return {0.,1./dt};
        double h=committed.previous_dt;
        return {-(dt/(dt+h))*(committed.flux-committed.previous_flux)/h,(1.+dt/(dt+h))/dt};
    }
    // Nonmutating history trial: safe to call repeatedly during Newton.
    Result trial(double B,double dt) const {
        if(!std::isfinite(B)||std::abs(B)>1.95)throw std::domain_error("AP2503 material domain");
        auto c=companion(dt);prepare(dt);
        Result out{};out.next.flux=B;out.next.previous_flux=committed.flux;out.next.previous_dt=dt;
        double d=B-committed.flux, bdot=c.value+c.slope*d, a=std::abs(B);
        double stop=0.,stopSlope=0.,rel=0.,relSlope=0.,rev=0.,revSlope=0.;
        for(size_t i=0;i<std::size(r);++i){
            double z0=committed.stop[i]+d,z=std::clamp(z0,-r[i],r[i]);
            out.next.stop[i]=z;stop+=w[i]*z;
            if(z0>-r[i]&&z0<r[i])stopSlope+=w[i];
        }
        for(size_t i=0;i<std::size(t);++i){
            // Exact Debye state evolution for piecewise-linear flux.
            double q=e[i]*committed.relax[i]+qgain[i]*d;
            out.next.relax[i]=q;rel+=tw[i]*q;relSlope+=tw[i]*qgain[i];
        }
        for(size_t i=0;i+1<std::size(k);++i){
            rev+=ks[i]*std::clamp(a-k[i],0.,k[i+1]-k[i]);
            if(a>=k[i]&&a<k[i+1])revSlope+=ks[i];
        }
        rev+=ks[std::size(ks)-1]*std::max(0.,a-k[std::size(k)-1]);
        if(a>=k[std::size(k)-1])revSlope+=ks[std::size(ks)-1];
        for(size_t i=0;i<std::size(s);++i){
            double x=std::tanh(a/s[i]);rev+=sw[i]*s[i]*x;revSlope+=sw[i]*(1.-x*x);
        }
        auto gm=interp(a,g,gw),vis=interp(a,v,vw);
        double sign=B>=0.?1.:-1.;
        double H=std::copysign(rev,B)+gm.value*stop+rel+vis.value*bdot;
        double dHdB=revSlope+gm.value*stopSlope+gm.slope*sign*stop+relSlope+vis.value*c.slope+vis.slope*sign*bdot;
        double eddy=lamination*lamination/(12*rho);
        out.field_A_m=H;out.magnetizing_A=(H+eddy*bdot)*path/turns;out.core_V=turns*area*bdot;
        out.dIdB=(dHdB+eddy*c.slope)*path/turns;out.dVdB=turns*area*c.slope;
        return out;
    }
    // Direct voltage-controlled nonlinear magnetizing-port stamp. Derivative
    // dI/dV = dIdB/dVdB; Norton companion Ieq=I-(dI/dV)*V.
    Result trial_voltage(double volts,double dt) const {
        auto c=companion(dt);
        return trial(committed.flux+(volts/(turns*area)-c.value)/c.slope,dt);
    }
    void commit(const Result& r0){committed=r0.next;}
    void reset(){committed=State{};}
};
}
