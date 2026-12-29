"""Selected output-referenced THD checks into 600Ω; finite settling explicitly
checked with adjacent coherent windows. No added noise or harmonic shaping.
"""
from full_circuit import Settings,replace,render
from bench import execute,control,read,harmonics,db
from magnetic_material import M6Candidate
from material_tests import loss
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json,numpy as np,math
P=Path(__file__).parent/'full_evidence'
s=Settings()
base=np.load(P/'flat'/'complex_ac.npz')
mat=np.load(P/'material_m6_material_600_250'/'complex_ac.npz')
m=loss(replace(s,magnetic=M6Candidate(.25,.9999,8.1e-9)),250e-6)
jobs=[('baseline',s,base,f,l) for f in (100,1000,5000,10000) for l in (4,18)]
jobs += [('m6',m,mat,f,l) for f in (100,1000) for l in (4,18)]
def run(j):
 name,s,a,hz,lev=j
 try:
  gain=20*np.log10(abs(np.interp(hz,a['f'],a['h'][:,0])))
  v=.775*10**((lev-gain)/20)*math.sqrt(2)
  # Adaptive solver, 250 steps/fundamental minimum, convergence screening.
  # Finite 40ms warm-up, 3 cycles analyzed, prior 3 cycles for comparison.
  dt=min(2e-6,1/(hz*250));warm=max(4,math.ceil(.04*hz));end=(warm+6)/hz;t0=warm/hz
  d=P/'dynamic'/f'spec_fast_{name}_{hz}_{lev}'
  execute(d,render(s,f'dc 0 ac 1 sin(0 {v} {hz})')+control(f'tran {dt} {end} {t0} {dt}\nwrdata wave.dat v(pin2)'),timeout=80)
  w=read(d,'wave.dat');t=w[:,0];y=w[:,1]
  if t[-1]<end-1e-9:raise RuntimeError('incomplete')
  z,thd,resid,dc=harmonics(t,y,hz,periods=3)
  sel=t<=t[-1]-3/hz;z0,thd0,res0,dc0=harmonics(t[sel],y[sel],hz,periods=3)
  ks={str(k):db(abs(z[k-1]/z[0])) for k in range(2,21)}
  out=db(abs(z[0])/math.sqrt(2)/.775)
  return dict(model=name,frequency_Hz=hz,target_dBm=lev,actual_output_dBm=out,THD_K2_K20_pct=thd,previous_window_pct=thd0,window_delta_pct_points=abs(thd-thd0),THD_20k_pct=100*math.sqrt(sum(10**(val/10) for k,val in ks.items() if int(k)*hz<=20000)),K2_dBc=ks['2'],K3_dBc=ks['3'],harmonics_dBc=ks,settling_residual_pct=100*resid/(abs(z[0])/math.sqrt(2)),max_step_us=dt*1e6,status='complete')
 except Exception as e:return dict(model=name,frequency_Hz=hz,target_dBm=lev,status='failed',error=str(e))
if __name__=='__main__':
 rows=[]
 with ThreadPoolExecutor(max_workers=3) as pool:
  for r in pool.map(run,jobs):
   rows.append(r);(P/'spec_tones.json').write_text(json.dumps(rows,indent=2));print(r,flush=True)
