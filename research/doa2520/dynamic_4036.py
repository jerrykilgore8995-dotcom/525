"""Diagnostic reverse-transit sensitivity and in-circuit effects.
The switching max is a constraint, not a measured typical. No new default."""
import re,json,argparse,math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from switching_4036 import switch
from bench import execute,read,control,header,harmonics,db,HERE
from extended_audit import CARDS_4036,audit_4036

def replace(c,card):return re.sub(r'(?im)^\.model A525_2N4036 [^\n]*','.model A525_2N4036 '+card,c)

def circuit_case(out,key,card,rail,load,level,freq):
    p=out/'circuit'/f'{key}_{rail}V_{load}R_{level}dBu_{freq}Hz'
    c,_=header('10p','published','cf-c0g-limit',25,rail,2,load,level=level,freq=freq)
    c=replace(c,card)
    dt=min(.15e-6,1/(freq*3000));stop=12/freq
    execute(p,c+control(f'tran {dt:.14g} {stop:.14g} {3/freq:.14g} {dt:.14g}\nwrdata wave.dat v(out)\nac dec 60 20 100Meg\nwrdata ac.dat v(out)'),timeout=90)
    w=read(p,'wave.dat');z,thd,resid,dc=harmonics(w[:,0],w[:,1],freq)
    aa=read(p,'ac.dat');f=aa[:,0];h=abs(aa[:,1]+1j*aa[:,2]);g=float(np.interp(1000,f,h))
    return dict(kind='circuit',card=key,rail_V=rail,load_Ohm=load,level_dBu=level,freq_Hz=freq,actual_out_dBu=db(abs(z[0])/math.sqrt(2)/.775),THD_pct=thd,residual_pct=resid/(abs(z[0])/math.sqrt(2))*100,
                K2_dBc=db(z[1]/z[0]),K3_dBc=db(z[2]/z[0]),ac_peak_dB=float(np.max(20*np.log10(h/g))))
def main():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=HERE/'dynamic_evidence');a=a.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    source=json.loads((HERE/'fit_evidence/curve-fit.json').read_text())['cards']
    cards={}
    for key,card in source.items():
        for tr in [40,80,120,160]:
            cards[key+'_TR'+str(tr)+'ns']=re.sub(r'\bTR=[^ )]+',f'TR={tr}n',card)
    with ThreadPoolExecutor(max_workers=6) as ex:
        r=list(ex.map(lambda kv:switch(out/'switching',*kv),cards.items()))
    # No claim of typical reverse transit time: choose 80ns as shared diagnostic
    # sensitivity point if the measured switching fixture meets its limit.
    selected={k:v for k,v in cards.items() if k.endswith('_TR80ns') and next(x for x in r if x['card']==k)['nominal_timing_met']}
    results={'switch_sensitivity':r,'selected_for_circuit_diagnostic':selected,'note':'TR sweep uses approximate switching maximum as a constraint; no typical TR measured. 80ns is a diagnostic corner, not a preferred/qualified device.'}
    (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    allcards={'MCE':CARDS_4036['MCE']}|selected
    jobs=[]
    for k,v in allcards.items():
        for rail,load,level,freq in [(18,600,17,1000),(18,600,17,10000),(15,75,20,1000),(20,75,20*math.log10(11/.775),20000)]:
            jobs.append((out,k,v,rail,load,level,freq))
    with ThreadPoolExecutor(max_workers=6) as ex:
        tests=list(ex.map(lambda arg:circuit_case(*arg),jobs))
    results['circuit_tests']=tests
    results['selected_device_audit']=[audit_4036(out,k,v) for k,v in selected.items()]
    (out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
