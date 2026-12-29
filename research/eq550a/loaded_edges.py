"""Application-level edge test with actual EQ loading and band-limited input."""
from concurrent.futures import ThreadPoolExecutor
from full_circuit import *
from full_measure import EVID
from bench import execute,control,read
import json
import numpy as np
def one(load,edge,method):
    label=f"edge_{load}_{edge}_{method}"
    d=EVID/'dynamic'/label
    s=replace(Settings(),load=load,method=method)
    e=f"{edge}u"
    c=render(s,f"dc 0 ac 1 pulse(0 .1 5u {e} {e} 250u 1m)")
    execute(d,c+control("tran .02u 150u 0 .02u\nwrdata wave.dat v(src) v(pin2) v(drive)"),timeout=60)
    w=read(d,"wave.dat");t=w[:,0]
    a,b=110e-6,145e-6;mask=(t>=a)&(t<=b);x=np.linspace(a,b,8192)
    def assess(y):
        z=np.interp(x,t,y)
        # Remove physical LF droop, not a high frequency component.
        trend=np.polyval(np.polyfit(x,z,1),x);z=z-trend
        f=np.fft.rfftfreq(len(x),x[1]-x[0]);sp=np.abs(np.fft.rfft(z*np.hanning(len(z))))
        peak=f[np.argmax(sp[1:])+1]
        return dict(tail_pp_mV=float(np.ptp(z)*1000),peak_residual_Hz=float(peak))
    return dict(label=label,load_ohm=load,rise_us=edge,method=method,complete=bool(t[-1]>=149.99e-6),output=assess(w[:,2]),drive=assess(w[:,3]))
if __name__=="__main__":
    js=[(l,e,m) for l in (600,10000) for e in (10,20) for m in ("gear",)]
    def run(j):
        try:return one(*j)|{"status":"complete"}
        except Exception as e:return dict(args=j,status="failed",reason=str(e))
    rows=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for row in pool.map(run,js):
            rows.append(row);print(row,flush=True);(EVID/"loaded_edges.json").write_text(json.dumps(rows,indent=2)+"\n")
