"""Independent differential/common-mode input test, closed-loop PSRR and
low-frequency rated output; diagnostic candidate, not certified production."""
import json,math,re,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from bench import execute,read,control,header,db,HERE
from build_model import render
from extended_audit import tone

def open_loop(out,rails,load):
    model,_=render('10p','published','cf-c0g-limit',25)
    # DC servo establishes a neutral output operating point. An ideal isolated
    # voltage-controlled servo applies a symmetric differential correction.
    # Two independent AC excitations then solve for differential + common-mode
    # gain without assuming the servo has zero AC leakage. Actual input pin
    # voltages drive the equations, not the stimulus source.
    traces=[]
    for excitation in ('diff','common'):
        p=out/'open_loop'/f'{rails}V_{load}R_{excitation}'
        circuit=f"""2520 independent input fixture
{model}
.temp 25
.options reltol=1e-8 abstol=1e-14 vntol=1e-10
Vpos vp 0 {rails}
Vneg vn 0 {-rails}
Vdiff diff 0 dc 0 ac {int(excitation=='diff')}
Vcm cm 0 dc 0 ac {int(excitation=='common')}
Eservo servo 0 out 0 1
Rservo servo fb 1G
Cservo fb 0 100u
Eplus drivep 0 value={{v(cm)+.5*(v(diff)-v(fb))}}
Eminus drivem 0 value={{v(cm)-.5*(v(diff)-v(fb))}}
VmeasureP drivep ip 0
VmeasureM drivem im 0
Xamp ip im out vp vn 0 trim DOA2520
Rload out 0 {load}
"""
        execute(p,circuit+control('op\nwrdata op.dat v(out) v(ip) v(im) i(VmeasureP) i(VmeasureM)\nac dec 80 .1 100Meg\nwrdata ac.dat v(out) v(ip) v(im) i(VmeasureP) i(VmeasureM)'))
        raw=read(p,'ac.dat'); op=read(p,'op.dat')[0]
        z=lambda i:raw[:,i]+1j*raw[:,i+1]
        yp=z(1);vp=z(3);vm=z(5);ip=z(7);im=z(9)
        traces.append((raw[:,0],yp,vp-vm,(vp+vm)/2,(ip-im)/2,(ip+im),op))
    f,y1,d1,c1,i1,cm1,op=traces[0];f2,y2,d2,c2,i2,cm2,op2=traces[1]
    assert np.allclose(f,f2)
    mat=np.stack([np.stack([d1,c1],axis=-1),np.stack([d2,c2],axis=-1)],axis=-2)
    # Solve both excitations for exact local linear coefficient of each mode.
    aa=np.linalg.solve(mat,np.stack([y1,y2],axis=-1)[...,None])[...,0]
    ii=np.linalg.solve(mat,np.stack([i1,i2],axis=-1)[...,None])[...,0]
    ad,acm=aa[:,0],aa[:,1]
    zd=1/ii[:,0]
    phase=np.unwrap(np.angle(ad))*180/np.pi
    csv=out/'open_loop'/f'{rails}V_{load}R.csv'
    np.savetxt(csv,np.c_[f,ad.real,ad.imag,acm.real,acm.imag,zd.real,zd.imag,phase],delimiter=',',comments='',header='Hz,Ad_real,Ad_imag,Acm_real,Acm_imag,Zdiff_real_Ohm,Zdiff_imag_Ohm,Ad_phase_deg')
    get=lambda xx,hz:float(np.interp(hz,f,xx))
    dbd=20*np.log10(abs(ad));dbcm=20*np.log10(abs(ad/acm))
    # DC spec comparison uses 0.1 Hz quasi-static linearization (label expressly).
    cross=np.where(abs(ad)<1)[0]
    return dict(kind='independent_input',rails_V=rails,load_Ohm=load,quasistatic_0p1Hz_gain_dB=get(dbd,.1),
          gain_1Hz_dB=get(dbd,1),gain_1kHz_dB=get(dbd,1000),input_diff_R_0p1Hz_Ohm=get(abs(zd),.1),
          input_diff_R_1kHz_Ohm=get(abs(zd),1000),CMRR_1Hz_dB=get(dbcm,1),CMRR_1kHz_dB=get(dbcm,1e3),
          input_bias_plus_nA=float(op[4]*1e9),input_bias_minus_nA=float(op[5]*1e9),
          input_current_offset_nA=float(abs(op[4]-op[5])*1e9),equivalent_input_offset_mV=float((op[2]-op[3])*1e3),
          unity_openloop_Hz=float(f[cross[0]]) if len(cross) else None,phase_at_unity_deg=float(phase[cross[0]]) if len(cross) else None)
def psrr(out,rails,load):
    ans={}
    for sign in ('pos','neg'):
        p=out/'psrr'/f'{rails}V_{load}R_{sign}'
        c,_=header('10p','published','cf-c0g-limit',25,rails,2,load,mode='noiseprobe')
        c=re.sub(r'^V'+sign+r' .*$',lambda m:m[0]+' ac 1',c,flags=re.M)
        execute(p,c+control('ac dec 60 10 100000\nwrdata ac.dat v(out)'))
        w=read(p,'ac.dat');f=w[:,0];gain=abs(w[:,1]+1j*w[:,2])
        # Nominal closed-loop noise gain 2; supply modulation on one rail.
        vals=20*np.log10(2/np.maximum(gain,1e-300))
        ans[sign]={str(hz):float(np.interp(hz,f,vals)) for hz in (50,60,100,120,1000,20000)}
    return dict(kind='PSRR',rail_V=rails,load_Ohm=load,input_referred_dB=ans)
def main():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=HERE/'independent_evidence');a=a.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    jobs=[]
    for r,v in [(15,7.75),(20,11)]:
        for load in [75,600,10000]:
            jobs.extend([(open_loop,(out,r,load)),(psrr,(out,r,load))])
            for f in [20,100,40000]:
                dt=1/(f*10000)*1e6
                jobs.append((tone,(out,r,load,f,v,dt)))
    def run(j):
        fn,args=j
        try:return fn(*args)|{'status':'complete'}
        except Exception as e:return {'kind':fn.__name__,'case':repr(args[1:]),'status':'failed','error':str(e)}
    rows=[]
    with ThreadPoolExecutor(max_workers=6) as ex:
        for x in ex.map(run,jobs):
            rows.append(x);print(json.dumps(x),flush=True)
            (out/'independent-results.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
