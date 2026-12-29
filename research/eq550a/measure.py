"""Reproducible independent circuit-block native SPICE tests, not 550A validation."""
import json, math
import numpy as np
from pathlib import Path
from model import library, MagneticFixture, transformer_fixture
from bench import execute, control, read, harmonics, db
from concurrent.futures import ThreadPoolExecutor
HERE=Path(__file__).resolve().parent
EVID=HERE/'evidence'
def base(lib,rail,source):
    return f"""550A circuit block fixture
{lib}
.temp 25
.options reltol=1e-7 abstol=1e-13 vntol=1e-9 trtol=2 method=trap
Vpos vp 0 {rail}
Vneg vn 0 {-rail}
{source}
"""
def buffer(load,part):
    d=EVID/f"buffer_{load}_{part}"
    lib=library()
    c=base(lib,15,"Vin src 0 dc 0 ac 1 sin(0 1.095 1000)")
    c+=f"Rsrc src ip 150\nXb ip out vp vn 0 {part}\nRload out 0 {load}\n"
    execute(d,c+control("op\nwrdata op.dat v(out) i(Vpos) i(Vneg) v(xb.q2c)\nac dec 50 20 20Meg\nwrdata ac.dat v(out) v(ip)\nnoise v(out) Vin dec 50 20 20000\nsetplot noise1\nwrdata noise.dat onoise_spectrum\ntran .25u 12m 3m .25u\nwrdata wave.dat v(out) v(ip)"),timeout=90)
    op=read(d,"op.dat")[0]; ac=read(d,"ac.dat")
    h=(ac[:,1]+1j*ac[:,2])/(ac[:,3]+1j*ac[:,4]);g=np.interp(1000,ac[:,0],abs(h))
    w=read(d,"wave.dat"); assert w[-1,0]>0.011999
    z,thd,resid,dc=harmonics(w[:,0],w[:,1],1000)
    n=read(d,"noise.dat")
    return dict(block="buffer",part=part,load_ohm=load,dc_out_v=op[1],pos_mA=-1000*op[2],neg_mA=1000*op[3],q2_emitter_V=op[4],gain_1k_db=db(g),phase_20k_deg=np.interp(20000,ac[:,0],np.angle(h,deg=True)),thd_pct=thd,noise_20_20k_uV=1e6*math.sqrt(np.trapezoid(n[:,1]**2,n[:,0])),valid_buffer=bool(abs(op[1])<.2 and abs(db(g))<1))
def transformer(L,K,C,ratio,load):
    d=EVID/f"tf_{L}_{K}_{C}_{ratio}_{load}"
    m=MagneticFixture(L,K,C)
    lib=library(m)
    c=base(lib,15,"Vin src 0 dc 0 ac 1 sin(0 .4 1000)")
    c+="Rsrc src ip 150\nXamp ip im drive vp vn 0 trim DOA2520\nRf drive im 1k\nRg im 0 1k\n"
    c+=transformer_fixture(ratio,load)
    cmds="op\nwrdata op.dat v(drive) v(s0) i(Vpos) i(Vneg)\nac dec 60 10 10Meg\nwrdata ac.dat v(drive) v(s0)\n"
    execute(d,c+control(cmds+"tran .25u 12m 3m .25u\nwrdata wave.dat v(drive) v(s0)"),timeout=90)
    a=read(d,"ac.dat"); h=a[:,3]+1j*a[:,4]; hd=a[:,1]+1j*a[:,2]; f=a[:,0]; g=np.interp(1000,f,abs(h))
    w=read(d,"wave.dat"); assert w[-1,0]>0.011999
    z,thd,_,_=harmonics(w[:,0],w[:,2],1000)
    za,thda,_,_=harmonics(w[:,0],w[:,1],1000)
    row=dict(block="2520_transformer_fixture",L_H=L,K=K,Cp_F=C,ratio=ratio,load_ohm=load,output_dBu=db(abs(z[0])/math.sqrt(2)/.775), gain_1k_dB=db(g),rel_30Hz_dB=db(np.interp(30,f,abs(h))/g),rel_20k_dB=db(np.interp(20000,f,abs(h))/g),max_gain_vs_1k_dB=db(np.max(abs(h))/g),phase_20k_deg=np.interp(20000,f,np.unwrap(np.angle(h))*180/np.pi),thd_amp_pct=thda,thd_secondary_pct=thd)
    # Native time-domain check under transformer load, separately.
    pulse=c.replace("sin(0 .4 1000)","pulse(0 .05 10u 10n 10n 40u 100u)")
    execute(d/'step',pulse+control("tran 10n 60u 0 10n\nwrdata step.dat v(drive) v(s0)"),timeout=90)
    x=read(d/'step',"step.dat");t=x[:,0]; y=x[:,1]; s=x[:,2]; assert t[-1]>59.999e-6
    tail=(t>35e-6)&(t<47e-6)
    pk=(t>10e-6)&(t<47e-6)
    step_target=np.median(y[tail])
    row.update(amp_step_end_V=step_target,amp_step_tail_pp_mV=1000*np.ptp(y[tail]),amp_step_overshoot_mV=1000*(np.max(y[pk])-step_target),secondary_step_tail_pp_mV=1000*np.ptp(s[tail]))
    return row
def main():
    EVID.mkdir(exist_ok=True)
    jobs=[(buffer,(r,p)) for r in (10000,47000) for p in ("EQ_BUFFER","EQ_BUFFER_REDRAW_LITERAL")]
    # Diagnostic sweeps only; not measured L/K values or installed turns ratio.
    jobs.extend((transformer,(L,K,8.1e-9,ratio,600)) for L in (.2,.3) for K in (.999,.9999) for ratio in (1,3))
    def run(j):
        fn,a=j
        try:return fn(*a)|{"status":"complete"}
        except Exception as e:return {"block":fn.__name__,"args":str(a),"status":"failed","reason":str(e)}
    rows=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for x in pool.map(run,jobs):
            rows.append(x);print(json.dumps(x),flush=True)
            (EVID/'results.json').write_text(json.dumps(rows,indent=2)+"\n")
if __name__=="__main__":main()
