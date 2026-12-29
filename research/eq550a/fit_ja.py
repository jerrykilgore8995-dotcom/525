"""Fit published material loops, not audio/EQ response. No AP2503 parameters asserted.
Compile via c++ and use scipy least-squares against digitized manufacturer DC data.
Fit uses actual branch H in A/m and virgin DC curve, with holdout alternating
points; low-amplitude behavior still must be validated against AC loss data.
"""
from pathlib import Path
import ctypes as ct, subprocess, numpy as np,json
from scipy.optimize import least_squares
P=Path(__file__).parent
def build():
 p=P/'ja_integrator.so'
 subprocess.run(['c++','-O3','-shared','-fPIC',str(P/'ja_integrator.cpp'),'-o',str(p)],check=True)
 lib=ct.CDLL(str(p));ptr=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
 lib.ja_loop.argtypes=[ptr,ct.c_double,ct.c_int,ct.c_int,ptr];lib.ja_loop.restype=ct.c_int
 lib.ja_step.argtypes=[ct.c_double,ct.c_double,ct.c_double,ptr];lib.ja_step.restype=ct.c_double
 return lib
def loop(lib,p,A,n=1000,cycles=3):
 out=np.zeros(2*(n+1));r=lib.ja_loop(np.ascontiguousarray(p,dtype='float64'),A,n,cycles,out)
 if r:return None
 return np.linspace(-A,A,n+1),out[:n+1],out[n+1:]
def transform(q):
 # Parameterize positive quantities and c in (0,1); alpha constraint
 # keeps irreversible and reversible denominators in physically stable range.
 # These domains are mathematical admissibility, not assumed component specs.
 ms,a,k=np.exp(q[:3]);c=1/(1+np.exp(-q[3]))
 alpha=(1/(1+np.exp(-q[4])))*min(3*a/(c*ms), (1-c)*k/(2*ms))
 return np.array([ms,a,k,c,alpha])
def main():
 lib=build();data=np.loadtxt(P/'m6_dc_half_loops.csv',skiprows=1,delimiter=',')[:,:4]
 # Alternating points in each measured curve, with full high-field branch
 # excluded from fitting if it falls in holdout subset.
 groups=[]
 for A in sorted(set(data[:,0])):
  ar=data[data[:,0]==A]
  groups.append((A,ar[::2],ar[1::2]))
 def predicted(p,part,n=1200,cycles=3):
  vals=[]
  for A,train,test in groups:
   ar=train if part==0 else test
   r=loop(lib,p,A,n,cycles)
   if r is None:return None
   b,up,down=r
   vals.append(np.c_[np.interp(ar[:,1],b,up),np.interp(ar[:,1],b,down)])
  return np.concatenate(vals)
 def obs(part):return np.concatenate([g[part+1][:,2:4] for g in groups])
 target=obs(0);scale=np.sqrt(1+abs(target))
 def fun(q):
  pr=predicted(transform(q),0)
  if pr is None:return np.ones(target.size)*1e4
  return ((pr-target)/scale).ravel()
 best=None
 # Start from measured scale of ~2 T / mu0, ~6 A/m coercive field.
 # Multiple starts prevent choosing a single arbitrary parameter seed.
 for a,k,c,ar in [(8,5,.25,-1),(15,10,.5,-.5),(5,20,.1,-1),(30,5,.7,0),(8,10,.9,0)]:
  q=np.array([np.log(2/1.2566370614359173e-6),np.log(a),np.log(k),np.log(c/(1-c)),ar])
  fit=least_squares(fun,q,max_nfev=130,diff_step=2e-4,
                  bounds=([np.log(1.7/1.2566370614359173e-6),-4,-4,-8,-8],
                          [np.log(3/1.2566370614359173e-6),9,9,8,8]))
  print(fit.cost,transform(fit.x),flush=True)
  if best is None or fit.cost<best.cost:best=fit
 p=transform(best.x)
 stats={}
 for part,label in [(0,'train'),(1,'holdout')]:
  y=obs(part);pr=predicted(p,part,3000,5)
  e=pr-y
  stats[label]={'rms_A_m':float(np.sqrt(np.mean(e*e))),
   'relative_L2_pct':float(100*np.linalg.norm(e)/np.linalg.norm(y)),
   'width_relative_L2_pct':float(100*np.linalg.norm((pr[:,0]-pr[:,1])-(y[:,0]-y[:,1]))/np.linalg.norm(y[:,0]-y[:,1])),
   'count':int(y.size)}
 out=dict(parameters=dict(zip(['Ms_A_m','a_A_m','k_A_m','c','alpha'],map(float,p))),stats=stats,source='Cleveland-Cliffs M6 DC chart, p25; not actual AP2503')
 (P/'full_evidence/ja_material_fit.json').write_text(json.dumps(out,indent=2));print(out,flush=True)
if __name__=='__main__':main()
