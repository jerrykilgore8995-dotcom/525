"""Continuous nuisance-fixture fit to JLM: no magnetic coefficient changes."""
from vintage_fast_validation import *
from scipy.optimize import least_squares
m=vintage().magnetic
trains=np.array([12,20,50,100])
idx=[int(np.where(fref==f)[0][0]) for f in trains]
target=np.sqrt(lo[idx]*hi[idx]);rows=[]
# All plausible ratio/load hypotheses independently; only test condition fitted.
for ratio,load in ((1,75),(1,600),(2,600),(3,600),(3,10000)):
    def err(x):
        rs=np.exp(x[0]);lev=x[1];vals=[]
        for f,t in zip(trains,target):
            a=perturb(m,float(f),float(lev),approx_transfer(m,float(f),float(rs),ratio,load))
            vals.append(20*np.log10(a/t) if a and a>0 else 50.)
        return vals
    fits=[least_squares(err,[np.log(rs),lev],bounds=([np.log(.05),-12],[np.log(1000),30]),max_nfev=70,diff_step=.002) for rs,lev in ((10,18),(40,20),(100,24))]
    fit=min(fits,key=lambda x:np.linalg.norm(x.fun))
    rows.append(dict(ratio=ratio,load_ohm=load,source_ohm=float(np.exp(fit.x[0])),input_dBu=float(fit.x[1]),train_error_dB=float(np.sqrt(np.mean(fit.fun**2)))))
rows.sort(key=lambda x:x['train_error_dB']); print('refined',rows,flush=True)
best=rows[0];out=[]
for f,low,high in zip(fref,lo,hi):
    H=tf(m,float(f),best['source_ohm'],best['ratio'],best['load_ohm'])
    r=hb(m,float(f),best['input_dBu'],H);r.update(f_Hz=float(f),ref_min_pct=float(low),ref_max_pct=float(high),train=float(f) in trains)
    out.append(r); print(r,flush=True)
    (E/'vintage_jlm_refined.json').write_text(json.dumps(dict(fixture=best,other_hypotheses=rows,rows=out),indent=2))
