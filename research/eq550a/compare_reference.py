"""Quantitative cross-check against publicly documented hardware-derived
TDR Q/shelf fit. The circuit is unchanged by this independent evaluator.
https://docs.tokyodawn.net/slickeq-custom-models-guide/ sec. 5 and 4.4.
The reference is a fit to measurements, not the raw data or unit's phase.
No TDR code or model is part of the circuit signal path.
"""
import json,csv
from pathlib import Path
import numpy as np
from full_metrics import halfwidth
P=Path(__file__).parent/'full_evidence'
data=json.loads((P/'all_settings.json').read_text())
curves=np.load(P/'all_curves.npz')
# Numeric Q values evaluated at available detents from published
# hardware-derived relationship; shelf pole frequencies at LF50/HF5000.
gains=np.array([2,4,6,9,12])
Q=dict(zip(gains,[.348464,.424816,.485056,.545206,.569104]))
lfpole=dict(zip(gains,1/(.002387+.0007859*gains)))
hfpole=dict(zip(gains,435.361+213.105*gains))
rows=[]
for r in data:
 if r['status']!='complete':continue
 f,db,ph=curves[r['label']].T
 g=r['gain_target_dB'];nom=r['nominal_Hz'];a=abs(g);G=10**(a/20)
 if not r['shelf']:
  p=1j*f/nom;A=np.sqrt(G);q=Q[a]
  # Standard analog reciprocal half-gain bandwidth bell, evaluator only.
  ref=(p*p+p*A/q+1)/(p*p+p/(A*q)+1)
 else:
  if r['band']=='lo':
   pole=lfpole[a]*nom/50;p=1j*f/pole;ref=(p+G)/(p+1)
  else:
   pole=hfpole[a]*nom/5000;p=1j*f/pole;ref=(G*p+1)/(p+1)
 if g<0:ref=1/ref
 target=20*np.log10(abs(ref));phase=np.angle(ref,deg=True)
 mask=(f>=20)&(f<=20000)
 err=db-target;pe=ph-phase
 row={k:r[k] for k in ('label','band','shelf','nominal_Hz','gain_target_dB','gain_at_nominal_dB','extremum_Hz','extremum_dB')}
 row.update(rms_dB=float(np.sqrt(np.mean(err[mask]**2))),max_abs_dB=float(np.max(abs(err[mask]))),phase_model_rms_deg=float(np.sqrt(np.mean(pe[mask]**2))),phase_model_max_deg=float(np.max(abs(pe[mask]))))
 if not r['shelf']:
  row['Q_reference']=float(Q[a]);row['Q_circuit']=r['Q_half_dB']
  row['Q_error_percent']=100*(r['Q_half_dB']/Q[a]-1) if r['Q_half_dB'] else None
  row['center_error_percent']=100*(r['extremum_Hz']/nom-1)
 else:
  row['pole_reference_Hz']=float(pole)
  # half dB point of reciprocal first order shelf is pole*sqrt(G) for LF, pole/sqrt(G) for HF
  mid=pole*(np.sqrt(G) if r['band']=='lo' else 1/np.sqrt(G))
  row['half_db_reference_Hz']=float(mid)
  row['circuit_gain_at_reference_half_dB']=float(np.interp(mid,f,db))
  row['half_db_error_dB']=float(np.interp(mid,f,db)-g/2)
 rows.append(row)
def stats(rows):
 def m(k):return np.array([r[k] for r in rows if r.get(k) is not None])
 d=dict(n=len(rows),curve_rms_dB=float(np.sqrt(np.mean(m('rms_dB')**2))),curve_worst_dB=float(max(m('max_abs_dB'))),relative_phase_fit_rms_deg=float(np.sqrt(np.mean(m('phase_model_rms_deg')**2))),relative_phase_fit_worst_deg=float(max(m('phase_model_max_deg'))))
 for k in ('Q_error_percent','center_error_percent','half_db_error_dB'):
  v=m(k)
  if len(v):d[k+'_mean_abs']=float(np.mean(abs(v)));d[k+'_worst_abs']=float(max(abs(v)))
 return d
summary={'all':stats(rows),'bell':stats([r for r in rows if not r['shelf']]),'shelf':stats([r for r in rows if r['shelf']])}
for b in ['lo','mid','hi']:
 for sh in [False,True]:
  v=[r for r in rows if r['band']==b and r['shelf']==sh]
  if v:summary[b+('_shelf' if sh else '_bell')]=stats(v)
summary['Q_by_boost_and_cut']=[]
for g in gains:
 for sign in [1,-1]:
  v=[r['Q_circuit'] for r in rows if not r['shelf'] and r['gain_target_dB']==g*sign and r['Q_circuit'] is not None]
  summary['Q_by_boost_and_cut'].append(dict(gain_dB=int(g*sign),ref=float(Q[g]),mean=float(np.mean(v)),min=float(min(v)),max=float(max(v)),n=len(v)))
summary['reciprocity']=[]
for r in rows:
 g=r['gain_target_dB']
 if g<=0:continue
 f,plus,pp=curves[r['label']].T
 _,minus,pm=curves[r['label'].rsplit('_',1)[0]+'_'+str(-g)].T
 mask=(f>=20)&(f<=20000)
 summary['reciprocity'].append(dict(label=r['label'],rms_dB=float(np.sqrt(np.mean((plus[mask]+minus[mask])**2))),max_abs_dB=float(max(abs(plus[mask]+minus[mask])))))
summary['reciprocity_aggregate']=dict(worst=max(r['max_abs_dB'] for r in summary['reciprocity']),rms=float(np.sqrt(np.mean([r['rms_dB']**2 for r in summary['reciprocity']]))))
(P/'reference_comparison.json').write_text(json.dumps(dict(summary=summary,rows=rows),indent=2))
with (P/'reference_comparison.csv').open('w') as fp:
 w=csv.DictWriter(fp,fieldnames=sorted(set().union(*(r.keys() for r in rows))));w.writeheader();w.writerows(rows)
print(json.dumps({k:v for k,v in summary.items() if k!='reciprocity'},indent=2))
