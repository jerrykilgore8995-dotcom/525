"""Loaded whole-circuit tone, noise, and step measurements. No 2520 edits."""
import json, math
from concurrent.futures import ThreadPoolExecutor
from full_circuit import *
from full_measure import ac,EVID,NODES
from bench import control, execute, read, harmonics, db
import numpy as np
def tone(s,label,freq,level,dt=.25e-6,warmup_cycles=3):
    d=EVID/'dynamic'/label
    gain=10**(level/20)*.775*math.sqrt(2)
    c=render(s, f"dc 0 ac 1 sin(0 {gain} {freq})")
    tmax=(warmup_cycles+9)/freq;t0=warmup_cycles/freq;step=min(dt,1/(freq*1000))
    nodes=["src","pin2" if s.output_high else "pin3","a1out","a4out","a3out","a5out","drive"]
    execute(d,c+control(f"tran {step} {tmax} {t0} {step}\nwrdata wave.dat "+" ".join(f"v({n})" for n in nodes)),timeout=100)
    a=read(d,"wave.dat")
    if a[-1,0]<tmax*.9999:raise RuntimeError("incomplete transient")
    result=dict(label=label,frequency_Hz=freq,input_dBu=level,load_ohm=s.load,max_step_s=step,point_count=len(a),warmup_cycles=warmup_cycles)
    for j,n in enumerate(nodes,1):
        z,thd,resid,dc=harmonics(a[:,0],a[:,j],freq)
        rms=abs(z[0])/math.sqrt(2)
        result[n]={"level_dBu":db(rms/.775),"THD_pct":thd,"THD_plus_nonharmonic_residual_pct":100*math.hypot(thd/100,resid/rms),"K_dBc":{str(i):db(abs(z[i-1]/z[0])) for i in range(2,21)},"residual_pct":resid/rms*100,"dc_V":dc}
    return result
def noise(s,label):
    d=EVID/'dynamic'/label
    execute(d,render(s)+control("noise v(pin2) Vin dec 100 20 20000\nsetplot noise1\nwrdata noise.dat onoise_spectrum inoise_spectrum"),timeout=60)
    a=read(d,"noise.dat");rms=float(np.sqrt(np.trapezoid(a[:,1]**2,a[:,0])))
    return dict(label=label,load_ohm=s.load,output_noise_uVrms=rms*1e6,output_noise_dBu=db(rms/.775),noise_20_20k=True)
def step(s,label):
    d=EVID/'dynamic'/label
    # A 100 mV finite-edge, 10kΩ or 600Ω external termination, all loading
    # including the transformer and feedback remains in the circuit.
    c=render(s,"dc 0 ac 1 pulse(0 .1 5u 0.1u .1u 300u 1m)")
    execute(d,c+control("tran .02u 100u 0 .02u\nwrdata wave.dat v(src) v(pin2) v(drive) v(a1out) v(a4out)"),timeout=60)
    a=read(d,"wave.dat");t=a[:,0]
    row=dict(label=label,load_ohm=s.load,complete=bool(t[-1]>=99.99e-6))
    for i,n in enumerate(["src","pin2","drive","a1out","a4out"],1):
        y=a[:,i];base=np.mean(y[t<4e-6]);tail=y[t>80e-6];peak=np.max(y[t>5e-6]);row[n]={"peak_V":float(peak-base),"tail_delta_V":float(np.mean(tail)-base),"tail_pp_V":float(np.ptp(tail))}
    return row
def main():
    s=Settings();jobs=[(tone,(s,"flat_600_1k_4",1000,4)),(tone,(s,"flat_600_1k_17",1000,17)),
      (tone,(replace(s,load=10000),"flat_10k_1k_4",1000,4)),(tone,(replace(s,mid=6,mf=2),"mid6_600_1k_4",1000,4)),
      (noise,(s,"noise_600")),(noise,(replace(s,load=10000),"noise_10k")),
      (step,(s,"step_600")),(step,(replace(s,load=10000),"step_10k"))]
    def run(j):
        try:return j[0](*j[1])|{"status":"complete"}
        except Exception as e:return dict(label=j[1][1],status="failed",reason=str(e))
    rows=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for row in pool.map(run,jobs):
            rows.append(row);(EVID/"dynamic.json").write_text(json.dumps(rows,indent=2)+"\n");print(row["label"],row["status"],flush=True)
if __name__=="__main__":main()
