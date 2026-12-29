"""Add Bertotti-type excess-field dynamics from published M6 loss tests.
This is a data-fitted material candidate; extrapolation beyond 50/60 Hz
and below 0.1 T is not independently measured. No audio target fit.
Classical eddy term separately derived from thickness and resistivity.
"""
from pathlib import Path
import numpy as np,json
from fit_ja import build,loop
from scipy.optimize import nnls
P=Path(__file__).parent
RHO=7650;RHO_E=51e-8;THICK=.00035
def fit():
    a=np.loadtxt(P/'m6_ac_loss.csv',skiprows=1,delimiter=',');amp=a[:,0]
    p=np.array(list(json.loads((P/'full_evidence/ja_material_fit.json').read_text())['parameters'].values()))
    lib=build()
    energy=[]
    for A in amp:
        b,u,d=loop(lib,p,A,2500,7);energy.append(np.trapezoid(u-d,b))
    energy=np.array(energy)
    # H_ex=eta(|B|) sign(dB/dt)*sqrt(|dB/dt|).
    # The positive coefficients are field-dependent loss, not K2/K3 targets.
    knots=np.r_[0,.1,.3,.5,.7,.9,1.1,1.3,1.5,1.7,1.9]
    t=2*np.pi*np.arange(8192)/8192
    rows=[];targets=[];base=[];actual=[]
    for i,A in enumerate(amp):
        B=abs(A*np.sin(t))
        basis=np.column_stack([np.interp(B,knots,np.eye(len(knots))[j]) for j in range(len(knots))])
        for j,f in enumerate((50.,60.)):
            v=2*np.pi*f*A*np.cos(t)
            x=np.mean(basis*abs(v[:,None])**1.5,axis=0)
            eddy=np.pi**2*THICK**2*f*f*A*A/(6*RHO_E)
            known=energy[i]*f+eddy
            target=a[i,j+1]*RHO*2.20462262185
            rows.append(x);targets.append(target-known);base.append(known);actual.append(target)
    X=np.array(rows);y=np.array(targets);base=np.array(base);actual=np.array(actual)
    # All measured levels and both frequencies. Positive dissipation only.
    train=np.repeat(np.arange(len(amp))%2==0,2)
    eta,_=nnls(X[train]/actual[train,None],y[train]/actual[train])
    pred=base+X@eta
    records=[]
    for i,(A,f) in enumerate((A,f) for A in amp for f in (50,60)):
        records.append(dict(B_T=float(A),f_Hz=f,measured_W_lb=float(actual[i]/(RHO*2.20462262185)),JA_eddy_W_lb=float(base[i]/(RHO*2.20462262185)),JA_dynamic_W_lb=float(pred[i]/(RHO*2.20462262185)),relative_error_pct=float(100*(pred[i]/actual[i]-1)),train=bool(train[i])))
    out=dict(knots_B_T=knots.tolist(),eta=eta.tolist(),holdout_RMS_relative_pct=float(100*np.sqrt(np.mean((pred[~train]/actual[~train]-1)**2))),train_RMS_relative_pct=float(100*np.sqrt(np.mean((pred[train]/actual[train]-1)**2))),original_JA_RMS_relative_pct=float(100*np.sqrt(np.mean((base/actual-1)**2))),rows=records)
    (P/'full_evidence/m6_dynamic_loss.json').write_text(json.dumps(out,indent=2))
    print({k:v for k,v in out.items() if k!='rows'},flush=True)
if __name__=='__main__':fit()
