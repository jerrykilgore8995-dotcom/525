"""Full connected circuit comparison against native reference; no plugin-targets."""
from pathlib import Path
import concurrent.futures as cf,json,math,subprocess,tempfile
import numpy as np
root=Path(__file__).resolve().parent
refroot=root.parent/'full_evidence'/'selected_2503_matrix'
levels=[(4,.775*2**.5*10**(.2)),(18,.775*2**.5*10**(.9))]
def test(job):
 label,fs,f,dbu,settings=job
 amp=.775*2**.5*10**(dbu/20)
 d=.3 if f<=100 else .06
 args=[str(root/'test'),str(fs),str(f),str(amp),*map(str,settings),str(d)]
 row=dict(label=label,fs_Hz=fs,f_Hz=f,level_dBu=dbu,args=args[4:])
 with tempfile.TemporaryDirectory() as p:
  r=subprocess.run(args,cwd=p,capture_output=True,text=True,timeout=120)
  row['log']=r.stdout+r.stderr
  if r.returncode:row['status']='failure';return row
  row['status']='complete'
  t,y=np.loadtxt(Path(p)/'trial.csv',delimiter=',').T
  m=t>t[-1]-.02 if f>=1000 else t>t[-1]-.1
  t=t[m];y=y[m]
  n=min(20,int(20000/f))
  x=np.column_stack([np.ones(len(t))]+[fn(2*np.pi*f*k*t) for k in range(1,n+1) for fn in (np.sin,np.cos)])
  v=np.linalg.lstsq(x,y,rcond=None)[0]; a=np.hypot(v[1::2],v[2::2])
  row.update(output_dBu=float(20*np.log10(a[0]/(.775*2**.5))),gain_dB=float(20*np.log10(a[0]/amp)),phase_deg=float(np.degrees(np.arctan2(v[2],v[1]))),THD_pct=float(100*np.linalg.norm(a[1:])/a[0]),K2_dBc=float(20*np.log10(a[1]/a[0])) if n>=2 else None,residual_pct=float(100*np.linalg.norm(y-x@v)/np.linalg.norm(y)))
  if (refroot/label/'complex_ac.npz').exists():
   z=np.load(refroot/label/'complex_ac.npz'); h=z['h'][:,0];fr=z['f'];rg=float(np.interp(f,fr,20*np.log10(abs(h))));ph=float(np.interp(f,fr,np.unwrap(np.angle(h)))*180/np.pi)
   row.update(native_reference_gain_dB=rg,native_reference_phase_deg=ph,gain_delta_dB=row['gain_dB']-rg,phase_delta_deg=(row['phase_deg']-ph+180)%360-180)
  return row
flat=[6,6,6,2,2,2,0,0,0,1,600]
jobs=[('flat',fs,f,d,flat) for fs in (176400,352800) for f in (1000,5000,10000) for d in (4,18)]
jobs += [('flat',176400,f,-18,flat) for f in (50,100,1000,5000,10000,20000)]
# small signal selected switch settings from exact native curves
for label,f,idx,det,freq in [('lo_0_12',50,0,11,0),('lo_2_-12',200,0,1,2),('mid_2_12',1500,1,11,2),('hi_2_-12',10000,2,1,2),('hi_4_12',15000,2,11,4)]:
 a=flat.copy();a[idx]=det;a[idx+3]=freq;jobs.append((label,176400,f,-18,a))
for label,idx,f,det in [('lo_shelf_0_12',0,50,11),('hi_shelf_2_12',2,10000,11)]:
 a=flat.copy();a[idx]=det;a[idx+3]=0 if idx==0 else 2;a[6 if idx==0 else 7]=1;jobs.append((label,176400,f,-18,a))
for f in (50,1000,15000):
 a=flat.copy();a[8]=1;jobs.append(('integration_600_filter',176400,f,-18,a))
a=flat.copy();a[2]=11;a[5]=4;jobs.append(("hi_4_12",352800,15000,-18,a));jobs.append(("flat",352800,20000,-18,flat))
if __name__=='__main__':
 out=[]
 with cf.ThreadPoolExecutor(max_workers=2) as pool:
  for row in pool.map(test,jobs):
   out.append(row);print(row['label'],row['fs_Hz'],row['f_Hz'],row['level_dBu'],row['status'],row.get('THD_pct'),row.get('gain_delta_dB'),row.get('phase_delta_deg'),flush=True);(root/'runtime_gate.json').write_text(json.dumps(out,indent=2)+'\n')
