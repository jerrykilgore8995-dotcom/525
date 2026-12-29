"""Trace interpretation sensitivities, not target-fit parameters."""
from full_circuit import *
from full_measure import ac
from concurrent.futures import ThreadPoolExecutor
import numpy as np,json
from pathlib import Path
S=Settings()
jobs=[]
for C in (250e-6,500e-6):
 for L in (.2,.25,.3):
  for load in (600,10000):
   jobs.append((f"c{C*1e6:g}_l{L:g}_{load}",replace(S,C41_F=C,magnetic=replace(S.magnetic,L_H=L),load=load)))
for x in (1000,1100,1200):
 for i in range(5):
  jobs.append((f"hf_{x}_{i}",replace(S,hf=i,hi=12,cap_overrides=(("C45",x*1e-12),("C50",x*1e-12)))))
for x in (330,390):
 jobs.append((f"hf_inner_{x}",replace(S,hf=2,hi=12,cap_overrides=(("C33",x*1e-12),("C48",x*1e-12)))))
for x in (75,600,10000):
 jobs.append((f"lowtap_{x}",replace(S,load=x,input_high=False,output_high=False)))
base=np.load("full_evidence/flat/complex_ac.npz")
def run(j):
 label,s=j
 try:
  _,_,f,h,op=ac(s,"refine_"+label)
  h=h[:,0];gain=20*np.log10(abs(h));rel=gain-np.interp(1000,f,gain);i=(f>=30)&(f<=20000)
  r=dict(label=label,success=True,gain_1k=float(np.interp(1000,f,gain)),flat_max_abs=float(np.max(abs(rel[i]))),rel_30=float(np.interp(30,f,rel)),rel_20k=float(np.interp(20000,f,rel)),phase_30=float(np.interp(30,f,np.unwrap(np.angle(h))*180/np.pi)))
  if label.startswith("hf_"):
   rel=20*np.log10(abs(h/base['h'][:,0]));ix=np.argmax(rel);r.update(peak_hz=float(f[ix]),peak_db=float(rel[ix]))
  return r
 except Exception as e:return dict(label=label,success=False,error=str(e))
with ThreadPoolExecutor(max_workers=4) as p: rows=list(p.map(run,jobs))
Path('full_evidence/refine_probe.json').write_text(json.dumps(rows,indent=2))
for r in rows:print(r,flush=True)
