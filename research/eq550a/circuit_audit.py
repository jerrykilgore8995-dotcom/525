"""Independent source-anchored 550A physical-circuit audit.
No transfer target is fed into netlist. Clone measurements are comparison
fixtures; only measured values are substituted, unmeasured parasitics remain
the previous candidate and are explicitly labeled.
"""
from pathlib import Path
from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
import json, math, numpy as np
from full_circuit import Settings,render
from full_measure import ac
from model import MagneticFixture,transformer_fixture
from bench import execute,control,read
P=Path(__file__).parent/'full_evidence'
BASE=Settings()
# Measurements from https://groupdiy.com/threads/api-2503-profile-4804-inductance-resistance.27104/
# 0.2-0.3 H is a recollection, not the LCR meter log; clone values were measured.
# The CineMag model / core and secondary DCR were not stated.
PROFILES={
    'original_recollection_200mH':(.2,6.8,6.7),
    'original_recollection_250mH':(.25,6.8,6.7),
    'original_recollection_300mH':(.3,6.8,6.7),
    'fabio_clone_1p3H':(1.3,8.8,8.8),
    'cinemag_sample_3p2H':(3.2,18.5,18.5),
    # DIY trifilar sample; no fourth winding actually measured. Diagnostic
    # only, not used as an AP2503 equivalent.
    'diy_trifilar_0p82H':(.82,47,50.5),
}
def magnetic(label):
    l,rp,rs=PROFILES[label]
    # Preserve candidate shorted-pair leakage Lsc = L*(1-K**2) rather
    # than erroneously changing leakage along with the open inductance.
    lsc=BASE.magnetic.L_H*(1-BASE.magnetic.K**2)
    return replace(BASE.magnetic,L_H=l,K=math.sqrt(1-lsc/l),Rprimary_Ohm=rp,Rsecondary_Ohm=rs)
def response(f,h):
    gain=20*np.log10(abs(h));r=gain-np.interp(1000,f,gain)
    x=np.r_[30,f[(f>30)&(f<20000)],20000]
    return dict(gain_1k_dB=float(np.interp(1000,f,gain)),
      relative_dB={str(k):float(np.interp(k,f,r)) for k in (20,30,50,100,1000,10000,20000,50000)},
      max_30_20k_dB=float(np.max(abs(np.interp(x,f,r)))),
      phase_30_deg=float(np.interp(30,f,np.unwrap(np.angle(h))*180/np.pi)),
      phase_20k_deg=float(np.interp(20000,f,np.unwrap(np.angle(h))*180/np.pi)))
def installed(j):
    label,s=j
    try:
        _,_,f,h,op=ac(s,'audit_installed_'+label)
        return dict(label=label,status='complete',load=s.load,L_H=s.magnetic.L_H,
        K=s.magnetic.K,Rprimary_Ohm=s.magnetic.Rprimary_Ohm,Rsecondary_Ohm=s.magnetic.Rsecondary_Ohm,
        coupling_uF=s.C41_F*1e6,**response(f,h[:,0]),drive= response(f,h[:,1]))
    except Exception as e:return dict(label=label,status='failed',error=str(e))
def fixture(j):
    label,ratio,load,rs=j;m=magnetic(label);d=P/f'audit_xf_{label}_{ratio}_{load}_{rs}'
    try:
        c='2503 source/termination test\n'+m.render()+f'Vin src 0 ac 1\nRsrc src drive {rs}\n'+transformer_fixture(ratio,load)
        execute(d,c+control('ac dec 80 10 1000000\nwrdata ac.dat v(s0) v(drive) i(Vin)'),timeout=25)
        a=read(d,'ac.dat');f=a[:,0];h=a[:,1]+1j*a[:,2];hd=a[:,3]+1j*a[:,4];i=-(a[:,5]+1j*a[:,6])
        z=hd/i
        return dict(label=label,ratio=ratio,load_ohm=load,source_ohm=rs,status='complete',
           **response(f,h),winding_transfer=response(f,h/hd),
           reflected_load_1k_ohm=float(np.interp(1000,f,abs(z))))
    except Exception as e:return dict(label=label,ratio=ratio,load_ohm=load,source_ohm=rs,status='failed',error=str(e))
def main():
    ji=[]
    for label in PROFILES:
        for c in (250e-6,500e-6):
            for load in (600,10000):
                ji.append((f'{label}_{c*1e6:g}_{load}',replace(BASE,magnetic=magnetic(label),C41_F=c,load=load)))
    jf=[(label,ratio,load,rs) for label in PROFILES
        for ratio,load in ((1,75),(2,300),(3,600),(3,10000)) for rs in (.1,75)]
    with ThreadPoolExecutor(max_workers=4) as p:
        fi=list(p.map(fixture,jf))
        (P/'audit_transformer_fixtures.json').write_text(json.dumps(fi,indent=2))
        rows=[]
        for r in p.map(installed,ji):
            rows.append(r);print(r['label'],r.get('relative_dB'),r.get('max_30_20k_dB'),r.get('status'),flush=True)
            (P/'audit_transformer_installed.json').write_text(json.dumps(rows,indent=2))
if __name__=='__main__':main()
