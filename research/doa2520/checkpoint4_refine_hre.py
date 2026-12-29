"""Checkpoint 4, queued experiment. Requires actual ngspice.
No output is written to checkpoint3 and no candidate is automatically promoted.
Jointly optimize h-re with Ccb, fT, saturation and all other ITT anchors.
Only a real solver run may generate a new candidate or score.
"""
import json, re, math
import numpy as np
from scipy.optimize import least_squares
from fit_bc414c import dc, ac, noise, modify, TARGET, HERE
from bench import read
ROOT=HERE/'checkpoint4_hre_evidence'
OLD=json.loads((HERE/'checkpoint3/bc414c-fit.json').read_text())
CARD=OLD['fit_card']
# MJC bounded to conventional graded/abrupt depletion-junction range.
# Values are sensitivity bounds, not characterized BC414C device parameters.
LIMITS={'IS':(1e-17,1e-12),'BF':(380,2000),'ISE':(1e-17,1e-10),
'NE':(1.1,3),'IKF':(.01,2),'BR':(.03,50),'RC':(.03,5),
'VAF':(10,150),'RE':(.005,2),'RB':(1,100),'VAR':(2,1000),
'CJC':(1e-12,20e-12),'MJC':(.2,.5),'VJC':(.4,1.1),
'TF':(1e-11,5e-9),'XCJC':(.10,1)}
EXTRA={'VAR':100,'XCJC':.95}
KEYS=list(LIMITS)
def get(k):
    m=re.search(r'(?i)\b'+k+r'=([^ )]+)',CARD)
    return float(m.group(1)) if m else EXTRA[k]
lo=np.log([LIMITS[k][0] for k in KEYS]);hi=np.log([LIMITS[k][1] for k in KEYS])
seed=np.clip(np.log([get(k) for k in KEYS]),lo+1e-7,hi-1e-7)
# 100uA Vbe remains held out; physical typical values not exact unit targets.
SCALE={'beta_10u':20,'beta_2m':30,'vbe_10u':.015,'vbe_2m':.015,
'vcesat_10m':.02,'vcesat_100m':.04,'vbesat_100m':.025,
'hfe':35,'hie_ohm':1000,'hoe_S':10e-6,'hre':5e-5,'Ccb_F':.15e-12,
'f_times_hfe_Hz':15e6}
def card(logx):return modify(CARD,**dict(zip(KEYS,np.exp(logx))))
def evaluate(c,folder):
    d,v,b=dc(c,folder/'dc');d.update(ac(c,folder/'ac',v))
    a=read(folder/'ac','h.dat')[0,1:];y=-(a[::2]+1j*a[1::2])
    hre=-y[2]/y[0]
    d.update(hre_real=float(hre.real),hre_imag=float(hre.imag))
    return d,v,b
def normalized(d,keys):return np.array([(d[k]-TARGET[k])/SCALE[k] for k in keys])
def main():
    ROOT.mkdir(exist_ok=True);results=[]
    old,v,b=evaluate(CARD,ROOT/'baseline')
    old.update(noise(CARD,ROOT/'baseline_noise',v,b))
    train=list(SCALE);others=[k for k in train if k!='hre']
    old_other=float(np.sqrt(np.mean(normalized(old,others)**2)))
    for weight in [.5,1,2,4]:
        def loss(x):
            try:
                d,_,_=evaluate(card(x),ROOT/'scratch')
                r=normalized(d,train);r[train.index('hre')]*=weight
                return np.r_[r,.20*(x-seed)]
            except Exception:return np.full(len(train)+len(KEYS),1e3)
        f=least_squares(loss,seed,bounds=(lo,hi),diff_step=.002,max_nfev=90)
        c=card(f.x);d,v,b=evaluate(c,ROOT/f'weight_{weight}')
        d.update(noise(c,ROOT/f'noise_{weight}',v,b))
        other=float(np.sqrt(np.mean(normalized(d,others)**2)))
        # Engineering acceptance screen, not a manufacturer-defined match.
        ok=(abs(d['hre']/TARGET['hre']-1)<abs(old['hre']/TARGET['hre']-1)
            and other<=old_other*1.1 and abs(d['Ccb_F']/TARGET['Ccb_F']-1)<=.05
            and abs(d['f_times_hfe_Hz']/TARGET['f_times_hfe_Hz']-1)<=.05
            and 450<=d['hfe']<=900 and 6000<=d['hie_ohm']<=15000
            and 380<=d['beta_2m']<=800 and d['hoe_S']<=110e-6
            and d['NF_30Hz_15kHz_dB']<=2.5 and abs(d['vbe_100u']-.55)<=.025)
        results.append(dict(weight=weight,card=c,predictions=d,
            normalized_other_RMS=other,eligible_for_further_test=bool(ok),
            at_bounds=[k for k,z,l,h in zip(KEYS,f.x,lo,hi) if min(z-l,h-z)<.002],
            nfev=f.nfev,optimizer=f.message))
        (ROOT/'results.json').write_text(json.dumps(dict(baseline=old,
            baseline_other_RMS=old_other,results=results),indent=2)+'\n')
    print('Do not promote until independent IV/CV/noise and loaded circuit reruns.')
if __name__=='__main__':main()
