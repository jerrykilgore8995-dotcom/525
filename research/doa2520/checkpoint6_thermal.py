"""Steady-state load-dependent junction temperatures, explicit free-air proxy.
No audio-rate thermal time constant or potted-package coupling is invented.
"""
from checkpoint6_load_audit import *
import re
# Exact source references in checkpoint6/README.md. Limits, NOT actual
# thermal resistance of the potted hardware. Same named BJT types.
RJA=dict(Q1=420,Q2=420,Q3=200,Q4=200,Q5=200,Q6=200,Q7=175,Q8=175,Q9=200)
def thermal(top,load,level):
    deck,_,dev=flat(top,'cf-y5p-r700-sl0-limit',2,load,level,pair='bc414c-itt-fit')
    path=EVID/'thermal'/f'{top}_{load}_{level}'
    # Keep all connected devices; only per-device SPICE DTEMP is updated
    # using period-averaged terminal power from the native solution.
    nodes=sorted({n for d in dev.values() for n in d['ports']+[d['ref']] if n!='0'}|{'out'})
    sig=['v('+n+')' for n in nodes]
    for name,d in dev.items():
        sig.extend(f'i(Vmon_{name}_{s})' for s in (['c','b'] if d['kind']=='bjt' else ['a']))
    def solve(offset,i):
        c=re.sub(r'^(Q[1-9]) (.+)$',lambda m:m.group(0)+f' dtemp={offset[m.group(1)]:.12g}',deck,flags=re.M)
        p=path/str(i)
        execute(p,c+control('tran .125u .012 .003 .125u\nwrdata wave.dat '+' '.join(sig)),timeout=120)
        w=read(p,'wave.dat'); assert w[-1,0]>.01199999
        t=w[:,0]; z,dc=phasors(t,w[:,1:]); out=z[:,nodes.index('out')]
        mask=t>=t[-1]-.008; tw=t[mask]; ww=w[mask,1:]
        power={}; idx=len(nodes)
        for name,d in dev.items():
            m=len(d['ports'])
            def v(n):return ww[:,nodes.index(n)] if n!='0' else 0
            volts=np.stack([v(p)-v(d['ref']) for p in d['ports']],axis=1)
            watts=np.sum(volts*ww[:,idx:idx+m],axis=1); idx+=m
            power[name]=float(np.trapezoid(watts,tw)/(tw[-1]-tw[0]))
        return power,100*np.linalg.norm(out[1:])/abs(out[0]),db(out[1]/out[0]),db(out[2]/out[0])
    offsets={q:0. for q in RJA}; history=[]
    for i in range(20):
        p,thd,k2,k3=solve(offsets,i)
        new={q:RJA[q]*p[q] for q in RJA}
        err=max(abs(new[q]-offsets[q]) for q in RJA)
        history.append(dict(iteration=i,temperature_rise_C=offsets.copy(),power_W=p,THD_pct=thd,K2_dBc=k2,K3_dBc=k3,max_fixedpoint_error_C=err))
        if err<.05: break
        if any(x>100 for x in new.values()):break
        # Damped numerical fixed-point iteration, not a physical time constant.
        offsets={q:(offsets[q]+new[q])/2 for q in RJA}
    return dict(top=top,load_ohm=load,level_dBu=level,ambient_C=25,theta_JA_C_per_W=RJA,converged=err<.05,iterations=history)
def run(args):
    try:return thermal(*args)|{'status':'complete'}
    except Exception as e:return dict(args=args,status='failed',why=repr(e))
if __name__=='__main__':
    jobs=list(product(['10p','q9'],[600,1e9],[17]))
    rows=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for x in pool.map(run,jobs):
            rows.append(x);(OUT/'thermal-results.json').write_text(json.dumps(rows,indent=2)+'\n')
            print(str(x)[:500],flush=True)
