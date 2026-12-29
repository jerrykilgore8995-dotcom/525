"""Actual passive operating voltages and dissipations: identify what must be
measured before assigning capacitor or resistor distortion parameters."""
import argparse,json,math,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from bench import header,execute,read,control,db,HERE
from build_model import val
def stress(out,rails,load,level,freq):
    p=out/f'{rails}V_{load}R_{level}dBu_{freq}Hz'
    circuit,rs=header('10p','published','cf-c0g-limit',25,rails,2,load,level=level,freq=freq)
    block=circuit.split('.subckt DOA2520 ')[1].split('.ends DOA2520')[0]
    parts=[dict(name=k,kind='resistor',a=a,b=b,value=r) for k,(a,b,r) in rs.items()]
    for line in block.splitlines():
        if re.match(r'^C[1-5] ',line):
            name,a,b,value=line.split(); parts.append(dict(name=name,kind='dielectric',a=a,b=b,value=float(value)))
    nodes=sorted({n for q in parts for n in [q['a'],q['b']]})
    def expression(n):
        return 'v('+n+')' if n in ['vp','vn','ip','im','out','trim'] else 'v(xamp.'+n+')'
    signals=' '.join(expression(n) for n in nodes)
    stop=12/freq;dt=min(.2e-6,1/(freq*3000))
    execute(p,circuit+control(f'tran {dt:.12g} {stop:.12g} {3/freq:.12g} {dt:.12g}\nwrdata stress.dat {signals}'),timeout=90)
    w=read(p,'stress.dat');t=w[:,0];sel=t>=t[-1]-8/freq;t=t[sel];w=w[sel]
    # numeric integration on native time grid, no downsampling
    avg=lambda x:float(np.trapezoid(x,t)/(t[-1]-t[0]))
    v={n:w[:,i+1] for i,n in enumerate(nodes)}
    rows=[]
    for q in parts:
        x=v[q['a']]-v[q['b']];dc=avg(x);rms=math.sqrt(avg((x-dc)**2))
        row=q|dict(DC_V=dc,AC_rms_V=rms,peak_abs_V=float(max(abs(x))),peak_to_peak_V=float(np.ptp(x)))
        if q['kind']=='resistor':
            row['mean_power_mW']=1000*avg(x*x)/q['value']
            row['AC_only_power_mW']=1000*rms*rms/q['value']
        rows.append(row)
    return dict(rail_V=rails,load_Ohm=load,target_dBu=level,freq_Hz=freq,parts=rows)
def main():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=HERE/'passive_evidence');a=a.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    jobs=[(out,18,600,17,1000),(out,18,600,17,10000),(out,15,75,20,1000),(out,20,75,db(11/.775),1000)]
    with ThreadPoolExecutor(max_workers=4) as ex:r=list(ex.map(lambda args:stress(*args),jobs))
    (out/'stress-results.json').write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()
