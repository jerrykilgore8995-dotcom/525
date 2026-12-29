"""Cross-check named vintage transistor model cards against published device limits.
Never treat a library card as validated solely because it has a part number.
"""
import json, argparse
from pathlib import Path
import numpy as np
from build_model import render
from bench import execute,read,control,HERE

def model_lines(cards):
    return render(cards=cards)[0].split(".subckt DOA2520")[0]

def device(out,card,name,polarity,vce,targets):
    folder=out/(card+"_"+name)
    model=model_lines(card)
    base=f"""Device audit {name} {card}
{model}
.temp 25
.options reltol=1e-8 abstol=1e-14
Vc c 0 {polarity*vce}
Vb b 0 {polarity*.6}
Q1 c b 0 {name}
"""
    execute(folder,base+control(f"dc Vb {polarity*.2} {polarity*1.3} {polarity*.0005}\nwrdata dc.dat v(b) i(Vc) i(Vb)"))
    wave=read(folder,"dc.dat"); ib=np.abs(wave[:,3]); ic=np.abs(wave[:,2])
    # Use interpolation at explicit collector current, not an assumed beta.
    results=[]
    for target in targets:
        if ic.max()<target: continue
        vbe=np.interp(target,ic,abs(wave[:,1])); base_i=np.interp(target,ic,ib)
        results.append(dict(Ic_A=target,Vbe_V=vbe,beta=target/base_i))
    return results

def cap(out,card,name,polarity,which,bias):
    folder=out/(card+"_"+name+"_"+which)
    # Leave other junction floating; an open terminal has no AC current.
    other="e" if which=="collector" else "c"; measured="c" if which=="collector" else "e"
    deck=f"""Junction CV {name} {which}
{model_lines(card)}
.temp 25
Vj {measured} 0 dc {polarity*bias} ac 1
Q1 c 0 e {name}
Rfloat {other} 0 1e15
"""
    execute(folder,deck+control("ac lin 1 1Meg 1Meg\nwrdata cap.dat i(Vj)"))
    z=read(folder,"cap.dat")[0]; return abs(z[2])/(2*np.pi*1e6)*1e12

def hf(out,card,name,polarity,vce,target):
    # Set base DC voltage from a dense swept fixture at target current.
    vbe=device(out,card,name,polarity,vce,[target])[0]["Vbe_V"]
    folder=out/(card+"_"+name+"_hf")
    deck=f"""Device short-circuit current gain {name}
{model_lines(card)}
.temp 25
Vc c 0 dc {polarity*vce}
Vb b 0 dc {polarity*vbe} ac 1
Q1 c b 0 {name}
"""
    execute(folder,deck+control("ac dec 100 1Meg 1Gig\nwrdata hfe.dat i(Vc) i(Vb)"))
    w=read(folder,"hfe.dat"); h=np.abs((w[:,1]+1j*w[:,2])/(w[:,3]+1j*w[:,4]))
    ix=np.where(h<1)[0]
    return dict(hfe_at_20MHz=float(np.interp(20e6,w[:,0],h)),hfe_at_100MHz=float(np.interp(100e6,w[:,0],h)),unity_current_gain_Hz=float(w[ix[0],0]) if len(ix) else None)

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,default=HERE/"device_evidence");a=p.parse_args();out=a.out.resolve()
    rows=[]
    for card in ("legacy","published"):
        for name,pol,vce,targets,cc,ce,hfi in [
            ("A525_TIS98",1,5,[.001,.01,.1],5,.5,.01),
            ("A525_2N3053",1,10,[.001,.01,.05,.15,.5],10,.5,.05),
            ("A525_2N4036",-1,10,[.0001,.05,.15,.5],10,.5,.05),
            ("A525_2N5087",-1,5,[.0001,.001,.01],5,.5,.01),
            ("A525_MATCH_N",1,5,[.0001,.001,.01],5,.5,.001),
        ]:
            r=dict(card=card,name=name,dc=device(out,card,name,pol,vce,targets),Ccb_pF=cap(out,card,name,pol,"collector",cc),Ceb_pF=cap(out,card,name,pol,"emitter",ce),**hf(out,card,name,pol,vce,hfi))
            rows.append(r)
    # MZ2361 forward point across temperature, preserving legacy Cj/TT provenance.
    for card in ("legacy","published"):
        for temp in (25,75,125):
            folder=out/f"mz2361_{card}_{temp}"
            diode="D1 a 0 A525_MZ2361" if card=="legacy" else "X1 a 0 MZ2361_PAIR"
            execute(folder,f"Stabistor DC characteristics\n{model_lines(card)}\n.temp {temp}\nI1 0 a .01\n{diode}\n"+control("dc I1 .0001 .02 .0001\nwrdata vf.dat v(a)"))
            w=read(folder,"vf.dat")
            rows.append(dict(card=card,name="MZ2361",temp_C=temp,Vf_10mA=float(np.interp(.01,w[:,0],w[:,1]))))
    (out/"device_results.json").write_text(json.dumps(rows,indent=2)+"\n")
    print(json.dumps(rows,indent=2))
if __name__=="__main__":main()
