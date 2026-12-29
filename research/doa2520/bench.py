"""Standalone, loaded component characterization. CSV outputs are simulations.
All voltage levels refer to RMS V/0.775 (dBu), not dBm unless R=600 ohms.
"""
import argparse,csv,json,math,subprocess,sys
from pathlib import Path
from itertools import product
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from build_model import render,excess_noise
HERE=Path(__file__).resolve().parent

def execute(folder,deck,timeout=45):
    folder.mkdir(parents=True,exist_ok=True)
    p=folder/"case.cir"; p.write_text(deck)
    proc=subprocess.run([sys.executable,str(HERE/"spice_runner.py"),str(p)],capture_output=True,text=True,timeout=timeout)
    (folder/"log.txt").write_text(proc.stdout+proc.stderr)
    if proc.returncode or any(s in proc.stdout.lower()+proc.stderr.lower() for s in ["analysis aborted","timestep too small","fatal error","unknown parameter","unrecognized parameter","error:"]):
        raise RuntimeError("SPICE error: "+str(folder))
def read(folder,name):
    x=np.atleast_2d(np.loadtxt(folder/name,skiprows=1))
    if not np.all(np.isfinite(x)): raise RuntimeError("nonfinite values")
    return x
def db(v): return 20*math.log10(max(abs(v),1e-300))
def header(topology,cards,passive,temp,rails,gain,load,capload=0,source=150,level=4,freq=1000,mode="signal",inject=None):
    model,rs=render(topology,cards,passive,temp,inject)
    vout=.775*10**(level/20)*math.sqrt(2)
    amp=vout/gain
    feedback="Vfb out im 0" if gain==1 else f"Rf out im {1000*(gain-1)}\nRg im 0 1000"
    if mode=="open": # servo via inductor: DC feedback, open at AC
        feedback="Lservo out im 1e6\nVdiff ref 0 dc 0 ac 1\nRdiff ref im 1k"
    sigac=1 if mode=="signal" else 0
    circuit=f"""2520 standalone verification
{model}
.temp {temp}
.options reltol=1e-7 abstol=1e-13 vntol=1e-9 trtol=2 method=trap
Vpos vp 0 {rails}
Vneg vn 0 {-rails}
Vin src 0 dc 0 ac {sigac} sin(0 {amp:.15g} {freq})
Rsrc src ip {source}
Xamp ip im out vp vn 0 trim DOA2520
{feedback}
Rload out 0 {load}
"""
    if capload: circuit+=f"Cload out 0 {capload}\n"
    if mode=="zout": circuit+="Iprobe 0 out DC 0 AC 1\n"
    return circuit,rs

def control(commands):
    return ".control\nset wr_vecnames\nset wr_singlescale\nset numdgt=15\n"+commands+"\n.endc\n.end\n"

def ac_case(out,topology,cards,passive,temp,rails,gain,load,capload=0,source=150):
    label=f"{topology}_{cards}_{passive}_T{temp}_V{rails}_G{gain}_R{load}_C{capload}_S{source}"
    folder=out/"ac"/label
    c,rs=header(topology,cards,passive,temp,rails,gain,load,capload,source)
    commands="op\nwrdata op.dat v(out) i(Vpos) i(Vneg) v(ip) v(im)\nac dec 60 5 100Meg\nwrdata ac.dat v(out) v(ip) v(im)\nnoise v(out) Vin dec 60 20 20000\nsetplot noise1\nwrdata noise.dat onoise_spectrum inoise_spectrum"
    # explicit deck paths remain under each case folder
    execute(folder,c+control(commands))
    op=read(folder,"op.dat")[0]; ac=read(folder,"ac.dat"); n=read(folder,"noise.dat")
    freq=ac[:,0]; h=ac[:,1]+1j*ac[:,2]
    g0=np.interp(1000,freq,abs(h))
    phase=np.unwrap(np.angle(h))*180/np.pi
    inband=(freq>=20)&(freq<=20000)
    rms=math.sqrt(np.trapezoid(n[:,1]**2,n[:,0]))
    # Full response CSV keeps complex values and group delay.
    np.savetxt(folder/"response.csv",np.column_stack([freq,20*np.log10(abs(h)),phase,-np.gradient(phase*np.pi/180,2*np.pi*freq)]),delimiter=",",header="Hz,abs_gain_dB,unwrapped_phase_deg,group_delay_s",comments="")
    # output impedance with load still attached; de-embed known parallel load.
    zfolder=folder/"zout"; zc,_=header(topology,cards,passive,temp,rails,gain,load,capload,source,mode="zout")
    execute(zfolder,zc+control("ac dec 60 20 20000\nwrdata z.dat v(out)"))
    z=read(zfolder,"z.dat"); zl=z[:,1]+1j*z[:,2]; y=1/zl-1/load-2j*np.pi*z[:,0]*capload
    zamp=1/y
    np.savetxt(folder/"zout.csv",np.c_[z[:,0],zamp.real,zamp.imag],delimiter=",",header="Hz,real_Ohm,imag_Ohm",comments="")
    return dict(kind="ac",topology=topology,cards=cards,passive=passive,temp_C=temp,rails_V=rails,gain=gain,load_Ohm=load,load_F=capload,source_Ohm=source,dc_offset_mV=op[1]*1e3,pos_idle_mA=-op[2]*1e3,neg_idle_mA=op[3]*1e3,abs_gain_1k_dB=db(g0),max_relative_audio_dB=float(np.max(abs(20*np.log10(abs(h[inband])/g0)))),phase_20k_deg=float(np.interp(20000,freq,phase)),peak_relative_dB=float(np.max(20*np.log10(abs(h)/g0))),zout_1k_Ohm=float(np.interp(1000,z[:,0],abs(zamp))),native_noise_out_uVrms=rms*1e6)

def harmonics(t,y,f,periods=8):
    # Interpolate just the two exact boundaries; integrate on native adaptive
    # timeline, including fractional step boundaries. Coherent integer cycles.
    end=t[-1]; start=end-periods/f
    ii=(t>start)&(t<end)
    ts=np.r_[start,t[ii],end]; ys=np.r_[np.interp(start,t,y),y[ii],y[-1]]
    theta=2*np.pi*f*ts
    weights=np.r_[np.diff(ts)[0]/2,(ts[2:]-ts[:-2])/2,np.diff(ts)[-1]/2]
    dc=np.sum(ys*weights)/(end-start)
    z=np.array([2*np.sum((ys-dc)*weights*np.exp(-1j*k*theta))/(end-start) for k in range(1,21)])
    thd=100*np.linalg.norm(z[1:])/abs(z[0])
    fit=dc+np.real(np.exp(1j*np.outer(theta,np.arange(1,21)))@z)
    resid=math.sqrt(np.sum((ys-fit)**2*weights)/(end-start))
    return z,thd,resid,dc

def tone_case(out,topology,cards,passive,temp,rails,gain,load,level,freq,step_us):
    label=f"{topology}_{cards}_{passive}_T{temp}_V{rails}_G{gain}_R{load}_L{level}_F{freq}_dt{step_us}"
    folder=out/"tone"/label
    c,_=header(topology,cards,passive,temp,rails,gain,load,level=level,freq=freq)
    dt=min(step_us*1e-6,1/(freq*2000))
    stop=12/freq
    execute(folder,c+control(f"tran {dt:.15g} {stop:.15g} {3/freq:.15g} {dt:.15g}\nwrdata wave.dat v(out) v(ip) i(Vpos) i(Vneg)"),timeout=90)
    w=read(folder,"wave.dat"); t=w[:,0]; y=w[:,1]
    if t[-1] < stop-1e-9 or np.any(np.diff(t)<=0): raise RuntimeError("incomplete/non-monotonic waveform")
    z,thd,resid,dc=harmonics(t,y,freq)
    zin,_,_,_=harmonics(t,w[:,2],freq)
    rms=abs(z[0])/math.sqrt(2)
    return dict(kind="tone",topology=topology,cards=cards,passive=passive,temp_C=temp,rails_V=rails,gain=gain,load_Ohm=load,level_target_dBu=level,freq_Hz=freq,step_us=dt*1e6,actual_out_dBu=db(rms/.775),gain_dB=db(z[0]/zin[0]),phase_deg=float(np.angle(z[0]/zin[0],deg=True)),thd_K2_K20_pct=thd,residual_beyond_K20_pct=100*resid/rms,dc_offset_mV=dc*1e3,even_pct=100*np.linalg.norm(z[1::2])/abs(z[0]),odd_pct=100*np.linalg.norm(z[2::2])/abs(z[0]),**{f"K{k}_dBc":db(z[k-1]/z[0]) for k in range(2,21)})

def noise_excess(out):
    folder=out/"noise_excess"; c,rs=header("10p","published","cf-c0g-limit",25,18,2,600)
    nodes=sorted({n for a,b,r in rs.values() for n in [a,b]}); nodes=[n for n in nodes if n not in ("vp","vn","out","ip","im","com","trim")]
    def node(n):
        return "v("+n+")" if n in ("vp","vn","out","ip","im","trim") else ("0" if n=="com" else f"v(xamp.{n})")
    allnodes=sorted({n for a,b,r in rs.values() for n in [a,b]})
    execute(folder,c+control("op\nwrdata dc.dat "+" ".join(node(n) for n in allnodes)+"\nnoise v(out) Vin dec 60 20 20000\nsetplot noise1\nwrdata noise.dat onoise_spectrum inoise_spectrum"))
    dc=read(folder,"dc.dat")[0,1:]; d=dict(zip(allnodes,dc)); n=read(folder,"noise.dat"); f=n[:,0]; total=n[:,1]**2
    summ=np.zeros_like(f); details=[]
    for name,(a,b,r) in rs.items():
        cc,_=header("10p","published","cf-c0g-limit",25,18,2,600,mode="noiseprobe",inject=name)
        sub=folder/name
        execute(sub,cc+control("ac dec 60 20 20000\nwrdata gain.dat v(out)"))
        g=read(sub,"gain.dat"); assert np.allclose(g[:,0],f)
        vdc=d[a]-d[b]
        # 1/f voltage noise PSD specified in RMS per decade at DC bias.
        # Norton equivalent current noise: S_v/R^2; integrate propagated PSD.
        psd=(abs(g[:,1]+1j*g[:,2])*excess_noise(r)*abs(vdc)/r)**2/(f*np.log(10))
        summ+=psd
        details.append(dict(resistor=name,ohms=r,vdc=vdc,output_excess_uVrms=math.sqrt(np.trapezoid(psd,f))*1e6))
    np.savetxt(folder/"spectrum.csv",np.c_[f,np.sqrt(total),np.sqrt(summ),np.sqrt(total+summ)],delimiter=",",header="Hz,native_VrtHz,carbon_excess_VrtHz,combined_VrtHz",comments="")
    (folder/"per_resistor.json").write_text(json.dumps(details,indent=2))
    return dict(kind="noise",native_noise_out_uVrms=math.sqrt(np.trapezoid(total,f))*1e6,carbon_excess_out_uVrms=math.sqrt(np.trapezoid(summ,f))*1e6,combined_out_uVrms=math.sqrt(np.trapezoid(total+summ,f))*1e6)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,default=HERE/"evidence");p.add_argument("--workers",type=int,default=4);p.add_argument("--smoke",action="store_true");a=p.parse_args();out=a.out.resolve()
    configs=[("10p","legacy","ideal"),("10p","published","ideal"),("10p","published","cf-c0g-limit")]
    jobs=[]
    for top,card,passive in configs:
        for rail,gain,load in ([(18,2,600)] if a.smoke else product([15,18],[1,2,10],[75,600,10000])):
            jobs.append((ac_case,(out,top,card,passive,25,rail,gain,load)))
        for level in ([4] if a.smoke else [4,17,20]):
            for load in ([600] if a.smoke else [75,600,10000]):
                jobs.append((tone_case,(out,top,card,passive,25,18,2,load,level,1000,.25)))
    if not a.smoke:
        for top in ["drawn","q9"]:
            jobs.append((ac_case,(out,top,"published","ideal",25,15,2,600)))
        for temp,load,cl in product([0,50,75],[600,10000],[0,1e-9]):
            jobs.append((ac_case,(out,"10p","published","cf-c0g-limit",temp,18,2,load,cl)))
        for freq in (100,5000,10000):
            for level in (4,17):
                jobs.append((tone_case,(out,"10p","published","cf-c0g-limit",25,18,2,600,level,freq,.25)))
        for dt in (.125,.0625):
            jobs.append((tone_case,(out,"10p","published","cf-c0g-limit",25,18,2,600,17,1000,dt)))
    def run(j):
        fn,args=j
        try: return fn(*args)|{"status":"complete"}
        except Exception as e: return {"kind":fn.__name__,"case":repr(args[1:]),"status":"failed","why":str(e)}
    out.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=a.workers) as exe:
        rows=[]
        for x in exe.map(run,jobs):
            rows.append(x); print(json.dumps(x),flush=True)
            (out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
    try: rows.append(noise_excess(out)|{"status":"complete"})
    except Exception as e: rows.append({"kind":"noise","status":"failed","why":str(e)})
    (out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with (out/"results.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
if __name__=="__main__":main()
