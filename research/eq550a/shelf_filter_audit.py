"""Separate shelf gain labeling from capacitor-bank frequency scaling, and
characterize S2 physical ladder with the finite input of original A6.
The reference calculations are measurement diagnostics, never signal path.
"""
from pathlib import Path
import math, json, numpy as np
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
from full_circuit import Settings,render
from full_measure import ac,NODES
from switch_decks import LF_BANKS
from bench import execute,control,read
P=Path(__file__).parent/'full_evidence'
s=Settings()
f0=[50,100,200,300,400]
cap=np.array([sum(v for _,v in LF_BANKS['S7C'][i:]) for i in range(5)])
def shelf():
    curves=np.load(P/'all_curves.npz')
    rows=[]
    for index,nom in enumerate(f0):
        for g in (-12,-9,-6,-4,-2,2,4,6,9,12):
            name=f'lo_shelf_{index}_{g}'
            f,y,phase=curves[name].T
            m=(f>=20)&(f<=20000)
            amp=float(np.max(np.sign(g)*y))
            pole_nom=1/(.002387+.0007859*abs(g))*nom/50
            pole_cap=1/(.002387+.0007859*abs(g))*cap[0]/cap[index]
            def prediction(gain,pole):
                G=10**(abs(gain)/20);p=1j*f/pole
                return np.sign(g)*20*np.log10(abs((p+G)/(p+1)))
            targets=[prediction(abs(g),pole_nom),prediction(amp,pole_nom),prediction(amp,pole_cap)]
            err=[float(np.sqrt(np.mean((y[m]-t[m])**2))) for t in targets]
            # Estimate falling half-gain crossing from the simulated extremum,
            # not from reading at the faceplate frequency.
            i=np.argmax(np.sign(g)*y);z=np.sign(g)*y
            d=np.flatnonzero(z[i:]<=amp/2)
            ix=i+d[0]
            half=float(np.exp(np.interp(amp/2,z[ix-1:ix+1][::-1],np.log(f[ix-1:ix+1][::-1]))))
            rows.append(dict(label=name,nominal_hz=nom,nominal_dB=g,cap_nF=cap[index]*1e9,actual_shelf_extremum_dB=float(np.sign(g)*amp),
                             measured_half_gain_Hz=half,nominal_pole_Hz=pole_nom,cap_ratio_pole_Hz=pole_cap,
                             rms_labeled_gain_dB=err[0],rms_actual_gain_dB=err[1],rms_actual_gain_cap_ratio_dB=err[2]))
    keys=['rms_labeled_gain_dB','rms_actual_gain_dB','rms_actual_gain_cap_ratio_dB']
    summary={k:float(np.sqrt(np.mean([r[k]**2 for r in rows]))) for k in keys}
    return dict(summary=summary,cap_bank_nF=list(cap*1e9),rows=rows)
def bpf_case(j,base=s,prefix="audit_bpf"):
    label,cm,cl=j
    # cm = ratio for two electrolytic HP capacitors; cl for two LP caps.
    # No chosen fitted values: symmetric sensitivity points +/-20%/10%
    # and modern nearby values 6.8u/0.68u (6.25% higher).
    # These are explicit tests only; exact vintage cap tolerances unknown.
    def run(on):
        d=P/f'{prefix}_{label}_{on}'
        c=render(replace(base,filter_in=on,cap_overrides=(("C1",6.4e-6*cm),("C2",.64e-6*cm),("C3",1e-8*cl),("C4",1e-9*cl))))
        execute(d,c+control('ac dec 160 10 100000\nwrdata ac.dat v(pin2) v(a6out) v(a1out)'),timeout=30)
        a=read(d,'ac.dat');return a[:,0],a[:,1::2]+1j*a[:,2::2]
    try:
        f,h=run(True);f2,ho=run(False);assert np.array_equal(f,f2)
        z=h[:,0]/ho[:,0];g=20*np.log10(abs(z));g-=np.interp(1000,f,g)
        ix=np.where(np.diff(np.sign(g+3)))[0]
        crossings=[]
        for i in ix:
            x=g[i:i+2];y=np.log(f[i:i+2]);order=x.argsort()
            crossings.append(float(np.exp(np.interp(-3,x[order],y[order]))))
        return dict(label=label,status='complete',HP_cap_ratio=cm,LP_cap_ratio=cl,
                    f3dB_Hz=crossings,
                    gain_dB={str(k):float(np.interp(k,f,g)) for k in (20,30,50,100,1000,10000,15000,17500,20000)},
                    phase_at_50_deg=float(np.interp(50,f,np.unwrap(np.angle(z))*180/np.pi)),
                    phase_at_15k_deg=float(np.interp(15000,f,np.unwrap(np.angle(z))*180/np.pi)))
    except Exception as e:return dict(label=label,status='failed',error=str(e))
if __name__=='__main__':
    sh=shelf();(P/'audit_lf_shelf.json').write_text(json.dumps(sh,indent=2));print(sh['summary'],flush=True)
    jobs=[('nominal',1,1),('HP_modern_6p8u_680n',6.8/6.4,1),('HP_minus20',.8,1),('HP_plus20',1.2,1),
          ('LP_minus10',1,.9),('LP_plus10',1,1.1)]
    with ThreadPoolExecutor(max_workers=3) as p:
        res=list(p.map(bpf_case,jobs))
    (P/'audit_bandpass.json').write_text(json.dumps(res,indent=2))
    for r in res:print(r,flush=True)
