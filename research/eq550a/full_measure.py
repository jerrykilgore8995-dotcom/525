"""First native SPICE characterization of the electrically connected circuit."""
from full_circuit import *
from bench import execute,control,read,db,harmonics
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,json, math,sys,os
HERE=Path(__file__).resolve().parent
EVID=HERE/"full_evidence"
NODES=["pin2","drive","a1out","a6out","a4out","a3out","a5out","a2plus","fbout","vp","vn"]
def ac(s,label,points=80):
    d=EVID/label
    out="pin2" if s.output_high else "pin3"
    nodes=[out]+NODES[1:]
    execute(d,render(s)+control("op\nwrdata op.dat "+" ".join("v("+n+")" for n in nodes)+" i(Vpos) i(Vneg)\nac dec "+str(points)+" 10 100000\nwrdata ac.dat "+" ".join("v("+n+")" for n in nodes)),timeout=35)
    w=read(d,"ac.dat");f=w[:,0];h=w[:,1::2]+1j*w[:,2::2]
    op=read(d,"op.dat")[0]
    np.savez_compressed(d/'complex_ac.npz',f=f,h=h,nodes=nodes,dc=op)
    return s,label,f,h,op
def main():
    EVID.mkdir(exist_ok=True)
    jobs=[(Settings(),"flat")]
    for band,freqs in [("lo","lf"),("mid","mf"),("hi","hf")]:
        for idx in range(5):
            for g in [-12,12]:
                s=replace(Settings(),**{band:g,freqs:idx})
                jobs.append((s,f"{band}_{idx}_{g}"))
    for band in ("lo","hi"):
        for idx in range(5):
            for g in (-12,12):
                s=replace(Settings(),**{band:g,("lf" if band=="lo" else "hf"):idx,("low_shelf" if band=="lo" else "high_shelf"):True})
                jobs.append((s,f"{band}_shelf_{idx}_{g}"))
    for g in [-9,-6,-4,-2,2,4,6,9]:
        for band in ("lo","mid","hi"):
            jobs.append((replace(Settings(),**{band:g}),f"{band}_2_{g}"))
    jobs += [(replace(Settings(),lo=12,mid=12,hi=12,eq_in=False),"bypass_all12"),(replace(Settings(),filter_in=True),"filter"),(replace(Settings(),lo=4,mid=-6,hi=2),"mixed"),(replace(Settings(),load=10000),"flat_10k")]
    def run(j):
        try:return ac(*j)
        except Exception as e: return (j[0],j[1],str(e))
    rows=[];ref=None
    with ThreadPoolExecutor(max_workers=3) as pool:
        for item in pool.map(run,jobs):
            s,label,*results=item
            if len(results)==1:
                row=dict(label=label,status="failed",error=results[0])
            else:
                f,h,op=results
                if label=="flat":ref=h[:,0]
                hh=h[:,0];g=20*np.log10(abs(hh));g1=np.interp(1000,f,g)
                rel=20*np.log10(abs(hh/ref)) if ref is not None else g-g1
                sel=(f>=20)&(f<=50000); ix=np.argmax(np.abs(rel[sel]));ix=np.where(sel)[0][ix]
                row=dict(label=label,status="complete",gain_1k_dB=float(g1),out_dc_V=float(op[1]),
                         drive_dc_V=float(op[2]),vp=float(op[10]),vn=float(op[11]),supply_pos_mA=float(-1000*op[12]),supply_neg_mA=float(1000*op[13]),
                         max_abs_diff_Hz=float(f[ix]),max_abs_diff_dB=float(rel[ix]),
                         relative_30_Hz_dB=float(np.interp(30,f,rel)),relative_1k_dB=float(np.interp(1000,f,rel)),relative_20k_dB=float(np.interp(20000,f,rel)),
                         gain_30Hz_dB=float(np.interp(30,f,g)),gain_20k_dB=float(np.interp(20000,f,g)))
                np.savetxt(EVID/label/"response.csv",np.c_[f,g,rel,np.unwrap(np.angle(hh))*180/np.pi],delimiter=",",header="Hz,gain_dB,relative_to_flat_dB,phase_deg",comments="")
            rows.append(row);print(json.dumps(row),flush=True)
            (EVID/"sweep.json").write_text(json.dumps(rows,indent=2)+"\n")
if __name__=="__main__":main()
