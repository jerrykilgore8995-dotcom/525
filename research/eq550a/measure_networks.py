"""Traceable source circuit sections. Not a whole EQ or match percentage."""
import json, math
from concurrent.futures import ThreadPoolExecutor
from model import *
from measure import base, EVID
from bench import control, execute, read, harmonics, db
import numpy as np
def input_case(mode):
    d=EVID/f"input_{mode}"
    c=base(INPUT_PAD,15,"Vin src 0 dc 0 ac 1")
    c+=f"Rsrc src {'high' if mode=='high' else 'low'} 150\nXpad high low 0 EQ_INPUT_PAD\n"
    execute(d,c+control("ac dec 60 10 100000\nwrdata ac.dat v(low) v(high) i(Vin)"))
    a=read(d,"ac.dat");h=a[:,1]+1j*a[:,2]; i=a[:,5]+1j*a[:,6]; f=a[:,0]
    return dict(block="input_pad",mode=mode,gain_1k_dB=db(np.interp(1000,f,abs(h))),Zin_1k_ohm=float(np.interp(1000,f,abs(-1/i-150))))
def filter_case(enabled):
    d=EVID/f"bpf_{enabled}"
    c=base(library()+bandpass(enabled),15,"Vin src 0 dc 0 ac 1")
    c+="Rsrc src inp 150\nXbp inp out vp vn 0 EQ_BANDPASS\nRload out 0 10000\n"
    execute(d,c+control("op\nwrdata op.dat v(out)\nac dec 100 5 100000\nwrdata ac.dat v(out)"))
    a=read(d,"ac.dat");f=a[:,0];h=a[:,1]+1j*a[:,2];g=np.interp(1000,f,abs(h)); rel=20*np.log10(abs(h)/g)
    lo=np.where((f<1000)&(rel<-3))[0];hi=np.where((f>1000)&(rel<-3))[0]
    np.savetxt(d/"response.csv",np.c_[f,rel,np.angle(h,deg=True)],delimiter=",",header="Hz,rel_1k_dB,phase_deg",comments="")
    return dict(block="bandpass",S2=enabled,gain_1k_dB=db(g),low_minus3_Hz=float(f[lo[-1]]) if len(lo) else None,high_minus3_Hz=float(f[hi[0]]) if len(hi) else None,rel_50Hz_dB=float(np.interp(50,f,rel)),rel_15k_dB=float(np.interp(15000,f,rel)))
def output_case(coupling,high,load,level):
    d=EVID/f"output_{coupling}_{high}_{load}_{level}"
    magnetic=MagneticFixture(.25,.9999,8.1e-9)
    gain=2*(3 if high else 1)
    amp=.775*10**(level/20)*math.sqrt(2)/gain
    c=base(library(magnetic),15,f"Vin src 0 dc 0 ac 1 sin(0 {amp} 1000)").replace("method=trap","method=gear")
    c+="Rsrc src ip 150\nXamp ip im drive vp vn 0 trim DOA2520\nRf drive im 1k\nRg im 0 1k\n"
    c+=installed_output(coupling,high,load)
    output="pin2" if high else "pin3"
    acd=d/'ac'
    execute(acd,c+control(f"ac dec 60 10 10Meg\nwrdata ac.dat v(drive) v({output})"))
    a=read(acd,"ac.dat");f=a[:,0];h=a[:,3]+1j*a[:,4];g=np.interp(1000,f,abs(h))
    row=dict(block="tapped_output_fixture",C41_F=coupling,high_level=high,load_ohm=load,L_H=magnetic.L_H,K=magnetic.K,Cp_F=magnetic.Cp_F,level_target_dBu=level,gain_1k_dB=db(g),rel_30Hz_dB=db(np.interp(30,f,abs(h))/g),rel_20k_dB=db(np.interp(20000,f,abs(h))/g))
    try:
        execute(d/'tone',c+control(f"tran .25u 12m 3m .25u\nwrdata wave.dat v(drive) v({output})"),timeout=90)
        w=read(d/'tone','wave.dat');assert w[-1,0]>0.011999
        z,thd,_,_=harmonics(w[:,0],w[:,2],1000); za,thda,_,_=harmonics(w[:,0],w[:,1],1000)
        row.update(actual_out_dBu=db(abs(z[0])/math.sqrt(2)/.775),thd_secondary_pct=thd,thd_amp_pct=thda,tone_status="complete")
    except Exception as e:row.update(tone_status="failed",reason=str(e))
    np.savetxt(acd/"response.csv",np.c_[f,20*np.log10(abs(h)/g),np.unwrap(np.angle(h))*180/np.pi],delimiter=",",header="Hz,rel_1k_dB,phase_deg",comments="")
    return row
def main():
    jobs=[(input_case,(x,)) for x in ("high","low")]+[(filter_case,(x,)) for x in (False,True)]
    jobs += [(output_case,(cf,high,load,level)) for cf in (250e-6,500e-6) for high in (False,True) for load,level in [(600,4),(10000,17)]]
    def run(j):
        try:return j[0](*j[1])|{"status":"complete"}
        except Exception as e:return dict(block=j[0].__name__,args=str(j[1]),status="failed",reason=str(e))
    rows=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for x in pool.map(run,jobs):
            rows.append(x);print(json.dumps(x),flush=True)
            (EVID/'network_results.json').write_text(json.dumps(rows,indent=2)+"\n")
if __name__=="__main__":main()
