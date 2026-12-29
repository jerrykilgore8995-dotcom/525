from coherent_fit import fit
from pathlib import Path
from full_circuit import Settings
from bench import read,db
import json,numpy as np,math
P=Path(__file__).parent/'full_evidence'
out=[]
for row in json.loads((P/'accepted_dynamic_tones.json').read_text()):
    if row['status']!='complete':continue
    d=P/'accepted_dynamic'/row['case'];w=read(d,'wave.dat');t=w[:,0];y=w[:,1];f=row['frequency_Hz']
    z,thd,res,dc,_=fit(t,y,f);keep=t<=t[-1]-3/f
    z0,thd0,res0,dc0,_=fit(t[keep],y[keep],f)
    z1,thd1,res1,dc1,trend=fit(t,y,f,drift=True)
    h={str(k):db(z[k-1]/z[0]) for k in range(2,21)}
    out.append(dict(case=row['case'],frequency_Hz=f,output_dBu=db(abs(z[0])/math.sqrt(2)/.775),THD_pct=thd,prior_pct=thd0,window_delta_pct_points=abs(thd-thd0),THD_20k_pct=100*np.linalg.norm([abs(z[k-1]/z[0]) for k in range(2,21) if k*f<=20000]),K_dBc=h,residual_pct=100*res/(abs(z[0])/math.sqrt(2)),drift_diagnostic_THD_pct=thd1,drift_V_per_window=trend))
(P/'accepted_dynamic_regression.json').write_text(json.dumps(out,indent=2)+'\n')
for r in out:print(r['case'],round(r['THD_pct'],6),round(r['THD_20k_pct'],6),round(r['window_delta_pct_points'],6),round(r['residual_pct'],6),round(r['drift_diagnostic_THD_pct'],6),round(r['drift_V_per_window'],8))
