"""Approximation of published SGS / Micro Electronics switching fixture.
Measured actual base drive; no direct fitting of dynamic parameters."""
import json,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from bench import execute,read,control,HERE
from extended_audit import CARDS_4036

def switch(out,key,card):
    p=out/key
    deck=f"""2N4036 datasheet switching fixture
.model DUT {card}
.temp 25
.options reltol=1e-7 abstol=1e-13
Vbb bias 0 4
Vcc rail 0 -30
Vin src 0 pulse(0 -8 5u 10n 10n 20u 100u)
Ccouple src biasnode 5u
Rtop bias biasnode 120
Rbottom biasnode 0 120
Rb biasnode base_drive 300
Vsense base_drive b 0
Q1 c b 0 DUT
Rc c rail 200
Cscope c 0 20p
Rscope c 0 1Meg
"""
    execute(p,deck+control('tran 2n 138u 98u 2n\nwrdata wave.dat v(src) v(c) i(Vsense)'),timeout=90)
    w=read(p,'wave.dat');t=w[:,0];vin=w[:,1];vout=w[:,2];ib=w[:,3]
    # Second pulse, using settled levels before/at end, 10/90 thresholds.
    off=float(np.mean(vout[(t>103e-6)&(t<104e-6)]))
    on=float(np.mean(vout[(t>123e-6)&(t<124e-6)]))
    l=(vout-off)/(on-off)
    def first_cross(y,threshold,lo,hi,direction):
        ii=np.where((t[:-1]>=lo)&(t[1:]<=hi)&((y[:-1]<threshold)&(y[1:]>=threshold) if direction>0 else (y[:-1]>threshold)&(y[1:]<=threshold)))[0]
        if not len(ii): return None
        i=ii[0]; return float(t[i]+(threshold-y[i])*(t[i+1]-t[i])/(y[i+1]-y[i]))
    inp=-vin/8
    start=first_cross(inp,.1,104e-6,106e-6,1); end=first_cross(inp,.9,124e-6,126e-6,-1)
    tr1=first_cross(l,.1,104e-6,125e-6,1);tr2=first_cross(l,.9,104e-6,125e-6,1)
    tf1=first_cross(l,.9,125e-6,137e-6,-1);tf2=first_cross(l,.1,125e-6,137e-6,-1)
    diff=lambda a,b:None if a is None or b is None else (a-b)*1e9
    ontime=diff(tr2,start);offtime=diff(tf2,end)
    fwd=abs(float(np.mean(ib[(t>123e-6)&(t<124e-6)])))*1000
    rev=abs(float(np.mean(ib[(t>125.02e-6)&(t<125.06e-6)])))*1000
    return dict(card=key,on_voltage_V=on,off_voltage_V=off,forward_base_mA=fwd,early_reverse_base_mA=rev,ton_ns=ontime,toff_ns=offtime,
        rise_ns=diff(tr2,tr1),fall_ns=diff(tf2,tf1),storage_approx_ns=diff(tf1,end),
        nominal_timing_met=bool(ontime is not None and offtime is not None and ontime<=110 and offtime<=700),
        fixture_note='Approximate loaded datasheet setup, no adjustment of base bias or instrument rise-time compensation. Exact timing limits require matched drive.')
def main():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=HERE/'switching_evidence');a=a.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    cards=CARDS_4036|json.loads((HERE/'fit_evidence/curve-fit.json').read_text())['cards']
    def go(args):
        try:return switch(out,*args)|{'status':'complete'}
        except Exception as e:return {'card':args[0],'status':'failed','error':str(e)}
    with ThreadPoolExecutor(max_workers=4) as ex:r=list(ex.map(go,cards.items()))
    (out/'switching-results.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':main()
