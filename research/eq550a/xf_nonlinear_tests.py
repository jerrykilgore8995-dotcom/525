"""Actual native SPICE 2:2 winding circuit. Compare, never fit to plot THD.
CMOQ-2S graph does not specify Rs on THD-v-frequency/amplitude panels;
sweep 40 and 150 ohms, 604 load (datasheet circuit). The sample is not
asserted to be a CMOQ-2S or genuine AP2503. Report all failures.
"""
from dataclasses import replace
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from transformer_profiles import equivalent
from magnetic_material import M6Candidate
from ja_spice import JACandidate
from bench import execute,control,read,harmonics,db
import numpy as np,json,math
P=Path(__file__).parent/'full_evidence'
base=equivalent(candidate='cinemag_sample').magnetic
def m6_from(obj,cls):return cls(L_H=obj.L_H,K=obj.K,Cp_F=obj.Cp_F,Rprimary_Ohm=obj.Rprimary_Ohm,Rsecondary_Ohm=obj.Rsecondary_Ohm)
modes={'fabio_virgin':equivalent(material=True).magnetic,'cinemag_ja':m6_from(base,JACandidate),'fabio_ja':m6_from(equivalent().magnetic,JACandidate),'cinemag_linear':base}
def run(j):
 name,rs,f,lev,spc=j
 d=P/'transformer_nonlinear'/f'{name}_{rs}_{f}_{lev}_{spc}'
 try:
  m=modes[name];amp=.775*10**(lev/20)*math.sqrt(2);dt=1/(f*spc);end=14/f
  # Source differential common mode ground reference does not change ideal 2:2 ratio.
  c='Quadfilar output transformer physical test\n'+m.render()+f'Vin src 0 sin(0 {amp:.16g} {f})\nRsrc src drive {rs}\nXtf drive prim_mid prim_mid 0 out sec_mid sec_mid 0 EQ_AP2503\nRload out 0 604\n.options reltol=1e-7 abstol=1e-12 vntol=1e-9 trtol=3 method=trap\n'
  extra=' v(xtf.bflux)' + (' v(xtf.hstate)' if 'ja' in name else '') if 'linear' not in name else ''
  execute(d,c+control(f'tran {dt} {end} {6/f} {dt}\nwrdata wave.dat v(out) v(drive) i(Vin){extra}'),timeout=70)
  a=read(d,'wave.dat');t=a[:,0];y=a[:,1]
  if t[-1]<end-1e-9:raise RuntimeError('transient incomplete')
  z,thd,res,dc=harmonics(t,y,f,periods=4);sel=t<t[-1]-4/f
  q,thd0,res0,dc0=harmonics(t[sel],y[sel],f,periods=4)
  row=dict(model=name,source_ohm=rs,load_ohm=604,f_Hz=f,input_dBu=lev,steps_per_cycle=spc,status='complete',output_dBu=db(abs(z[0])/math.sqrt(2)/.775),THD_pct=thd,previous_THD_pct=thd0,delta_pct_points=abs(thd-thd0),residual_pct=100*res/(abs(z[0])/math.sqrt(2)),K2_dBc=db(z[1]/z[0]),K3_dBc=db(z[2]/z[0]),harmonics_dBc={str(k):db(z[k-1]/z[0]) for k in range(2,21)})
  if extra:row['peak_abs_B_T']=float(max(abs(a[t>t[-1]-4/f,4])))
  if 'ja' in name:
   sel=t>t[-1]-4/f
   row['loop_energy_J_m3']=float(np.trapezoid(a[sel,5],a[sel,4])/4)
  return row
 except Exception as e:return dict(model=name,source_ohm=rs,load_ohm=604,f_Hz=f,input_dBu=lev,steps_per_cycle=spc,status='failed',error=str(e))
if __name__=='__main__':
 jobs=[(name,rs,f,lev,1000) for name in ('fabio_virgin','fabio_ja','cinemag_ja','cinemag_linear') for rs in (40,150) for f,lev in ((20,0),(20,14),(20,28),(50,14),(1000,0))]
 # Independent time-step test at 20 Hz/high drive and 1 kHz.
 jobs +=[(name,40,f,lev,2000) for name in ('fabio_virgin','cinemag_ja') for f,lev in ((20,28),(1000,0))]
 rows=[]
 with ThreadPoolExecutor(max_workers=5) as p:
  for r in p.map(run,jobs):
   rows.append(r);(P/'xf_nonlinear_tests.json').write_text(json.dumps(rows,indent=2));print(r['model'],r['f_Hz'],r['input_dBu'],r['source_ohm'],r.get('THD_pct'),r.get('peak_abs_B_T'),r['status'],r.get('error',''),flush=True)
