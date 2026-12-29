"""Summarize physical curves without target fitting; full 250 single-band sweeps."""
import json,csv,math
from concurrent.futures import ThreadPoolExecutor
from full_circuit import *
from full_measure import ac,EVID as ROOT
from selected_reference import selected_ac as accepted_ac
EVID=ROOT/"selected_2503_matrix"
from bench import read
import numpy as np
FREQS={"lo":[50,100,200,300,400],"mid":[400,800,1500,3000,5000],"hi":[5000,7000,10000,12500,15000]}
def metric(label,s):
    archive=EVID/label/"complex_ac.npz"
    if archive.exists():
        a=np.load(archive);return a['f'],a['h'][:,0]
    _,_,f,h,op=ac(s,"selected_2503_matrix/"+label);return f,h[:,0]
def halfwidth(f,g,peak_i,sign):
    """Half gain in dB, not a constant/3dB skirt convention."""
    h=sign*g;pk=h[peak_i];q=pk/2
    a=np.where(h[:peak_i]<q)[0];b=np.where(h[peak_i:]<q)[0]
    if len(a)==0 or len(b)==0:return None,None,None
    l=a[-1];r=peak_i+b[0]
    fl=np.exp(np.interp(q,h[l:l+2],np.log(f[l:l+2])))
    fh=np.exp(np.interp(q,h[r-1:r+1][::-1],np.log(f[r-1:r+1][::-1])))
    return float(fl),float(fh),float(f[peak_i]/(fh-fl))
def main():
    EVID.mkdir(exist_ok=True)
    f,ref=metric("flat",accepted_ac());rows=[];jobs=[]
    for b,fk in [("lo","lf"),("mid","mf"),("hi","hf")]:
        for i,nom in enumerate(FREQS[b]):
            for g in GAIN_POS:
                if g==0:continue
                for shelf in ([False,True] if b!="mid" else [False]):
                    lab=f"{b}_{'shelf_' if shelf else ''}{i}_{g}"
                    d={b:g,fk:i}
                    if shelf:d["low_shelf" if b=="lo" else "high_shelf"]=True
                    jobs.append((lab,replace(accepted_ac(),**d),b,i,g,shelf,nom))
    def run(job):
        label,s,b,i,g,shelf,nom=job
        try:
            fq,h=metric(label,s);assert np.allclose(fq,f)
            rel=20*np.log10(abs(h/ref));peak_i=np.argmax(np.sign(g)*rel)
            row=dict(label=label,status="complete",band=b,shelf=shelf,nominal_Hz=nom,gain_target_dB=g,
                     gain_at_nominal_dB=float(np.interp(nom,f,rel)),extremum_Hz=float(f[peak_i]),extremum_dB=float(rel[peak_i]),
                     phase_at_nominal_deg=float(np.interp(nom,f,np.unwrap(np.angle(h/ref))*180/np.pi)))
            if not shelf:
                x=np.log(f[peak_i-1:peak_i+2]); y=rel[peak_i-1:peak_i+2]*np.sign(g)
                a,c,d0=np.polyfit(x,y,2); peak=np.exp(-c/(2*a)); row["extremum_Hz"]=float(peak); row["extremum_dB"]=float(np.sign(g)*np.polyval([a,c,d0],-c/(2*a)))
                fl,fh,q=halfwidth(f,rel,peak_i,np.sign(g));row.update(halfboost_lower_Hz=fl,halfboost_upper_Hz=fh,Q_half_dB=q)
            return row,np.c_[f,rel,np.unwrap(np.angle(h/ref))*180/np.pi]
        except Exception as e:return dict(label=label,status="failed",reason=str(e)),None
    # Use exact 80 points/decade same as initial suite.
    curves={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for r,c in pool.map(run,jobs):
            rows.append(r)
            if c is not None:curves[r["label"]]=c
            if len(rows)%25==0:print(len(rows),flush=True)
            (EVID/"all_settings.json").write_text(json.dumps(rows,indent=2)+"\n")
    np.savez_compressed(EVID/"all_curves.npz",**curves)
    fieldnames=sorted(set().union(*(r.keys() for r in rows)))
    with (EVID/"all_settings.csv").open("w") as fp:
        w=csv.DictWriter(fp,fieldnames=fieldnames);w.writeheader();w.writerows(rows)
if __name__=="__main__":main()
