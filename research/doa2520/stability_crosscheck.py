"""Check whether predicted capacitive-load ringing is integration artifact.
Rebuild the fixture instead of relying on stored waveforms."""
import re,json,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from bench import execute,read,control,header,HERE

def case(out,rails,method,dt):
    p=out/f'{rails}V_{method}_{dt}ns'
    c,_=header('10p','published','cf-c0g-limit',25,rails,1,600,1e-9)
    c=re.sub(r'^Vin .*$', 'Vin src 0 pulse(0 .1 10u 10n 10n 30u 70u)',c,flags=re.M)
    c=c.replace('method=trap','method='+method)
    execute(p,c+control(f'tran {dt}n 75u 0 {dt}n\nwrdata wave.dat v(out)'),timeout=90)
    w=read(p,'wave.dat');t=w[:,0];y=w[:,1];m=(t>30e-6)&(t<39e-6)
    yy=y[m];tt=t[m]
    # use uniform resampling solely for identifying dominant ringing frequency
    u=np.arange(30e-6,39e-6,dt*1e-9);s=np.interp(u,tt,yy);s-=s.mean()
    z=abs(np.fft.rfft(s*np.hanning(len(s))));f=np.fft.rfftfreq(len(s),dt*1e-9)
    fpk=float(f[np.argmax(z[1:])+1])
    return dict(rails_V=rails,method=method,maxstep_ns=dt,tail_ripple_peak_to_peak_V=float(np.ptp(yy)),dominant_tail_frequency_Hz=fpk if np.ptp(yy)>1e-5 else None)
def main():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=HERE/'stability_evidence');a=a.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
    jobs=[(o,r,m,dt) for r in (15,20) for m in ('trap','gear') for dt in (5,2.5,1.25)]
    with ThreadPoolExecutor(max_workers=6) as ex:results=list(ex.map(lambda x:case(*x),jobs))
    (o/'stability-results.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
