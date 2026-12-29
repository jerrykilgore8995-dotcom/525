"""Whole transistor circuit with accepted small-signal transformer.
Core distortion is isolated separately in vintage_connected_hb.py.
Output reference +4/+18 dBu; adjacent windows and harmonics preserved.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np,math,json
from full_circuit import render,replace
from full_measure import ac,EVID
from accepted_reference import accepted_ac
from full_dynamic import noise
from bench import execute,control,read,harmonics,db
def tone(job):
    name,s,f,lev,acfile,dt=job
    try:
        a=np.load(acfile);gain=20*np.log10(abs(np.interp(f,a['f'],a['h'][:,0])))
        v=.775*10**((lev-gain)/20)*math.sqrt(2)
        step=min(dt,1/(f*250));warm=max(4,math.ceil(.04*f));end=(warm+8)/f;t0=warm/f
        d=EVID/'accepted_dynamic'/name
        execute(d,render(s,f'dc 0 ac 1 sin(0 {v} {f})')+control(f'tran {step} {end} {t0} {step}\nwrdata wave.dat v(pin2) v(xtf.bflux) v(drive)'),timeout=100)
        w=read(d,'wave.dat');t=w[:,0];y=w[:,1]
        if t[-1]<end-1e-8:raise RuntimeError('incomplete waveform')
        z,thd,resid,dc=harmonics(t,y,f,periods=3)
        sel=t<=t[-1]-3/f;z0,thd0,res0,dc0=harmonics(t[sel],y[sel],f,periods=3)
        ks={str(k):db(abs(z[k-1]/z[0])) for k in range(2,21)}
        return dict(case=name,status='complete',frequency_Hz=f,target_output_dBu=lev,actual_output_dBu=db(abs(z[0])/math.sqrt(2)/.775),load_ohm=s.load,THD_K2_K20_pct=thd,THD_20k_pct=100*math.sqrt(sum(10**(val/10) for k,val in ks.items() if int(k)*f<=20000)),K_dBc=ks,window_delta_pct_points=abs(thd-thd0),residual_pct=100*resid/(abs(z[0])/math.sqrt(2)),max_step_us=step*1e6,peak_B_T=float(max(abs(w[:,2]))))
    except Exception as e:return dict(case=name,status='failed',error=str(e))
def main():
    base=EVID/'accepted_2503_matrix';jobs=[]
    for load in (600,10000):
        s=accepted_ac(load);p=base/f'integration_{load}_flat'/'complex_ac.npz'
        for f in (100,1000,5000,10000):
            for lev in (4,18):
                jobs.append((f'flat_{load}_{f}_{lev}',s,f,lev,p,2e-6))
    for l,s,p in [('mid6',replace(accepted_ac(),mid=6),base/'mid_2_6'/'complex_ac.npz'),('mixed',replace(accepted_ac(),lo=4,mid=-6,hi=2,low_shelf=True,high_shelf=True),base/'integration_600_mixed'/'complex_ac.npz')]:
        for f in (1000,5000):jobs.append((f'{l}_{f}_4',s,f,4,p,2e-6))
    out=[]
    with ThreadPoolExecutor(max_workers=4) as ex:
        for r in ex.map(tone,jobs):
            out.append(r);print(r,flush=True);(EVID/'accepted_dynamic_tones.json').write_text(json.dumps(out,indent=2)+'\n')
    rows=[]
    for l in (600,10000):
        s=accepted_ac(l)
        for label,z in [('flat',s),('mixed',replace(s,lo=4,mid=-6,hi=2,low_shelf=True,high_shelf=True)),('filter',replace(s,filter_in=True))]:
            try:r=noise(z,f'accepted_{l}_{label}')|{'status':'complete'}
            except Exception as e:r={'label':label,'load_ohm':l,'status':'failed','error':str(e)}
            rows.append(r);print(r,flush=True)
    (EVID/'accepted_dynamic_noise.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
