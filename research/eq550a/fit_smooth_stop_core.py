"""Inverse, passive Prandtl-Ishlinskii material model fitted to actual M6 loops.
H(B)=H_rev(B)+sum w_i stop(B,r_i). Positive stop weights dissipate energy.
Dynamic loss uses positive Debye magnetic relaxation (linear at low B)
and independently measured classical eddy term. Not an audio waveshaper.
"""
from pathlib import Path
import numpy as np,json
from scipy.optimize import lsq_linear, least_squares
P=Path(__file__).parent
E=P/'full_evidence'
a=np.genfromtxt(P/'m6_dc_half_loops.csv',delimiter=',',names=True)
B=a['B_T']; A=a['peak_B_T']
# Multiscale reversible slopes and domain-wall switching thresholds.
# Centers are numerical basis discretization, not independently measured walls.
R=np.geomspace(.0004,1.72,100)
centers=np.geomspace(.001,1.5,13)
Wgt=np.exp(-.5*(np.log(R[:,None]/centers)/.48)**2)
Wgt/=Wgt.sum(axis=0)
S=np.geomspace(.001,.5,7)
K=np.array([0,.05,.15,.3,.5,.7,.9,1.1,1.25,1.4,1.5,1.6,1.7,1.8,1.9,1.95])
def ramps(b):
    return np.c_[np.clip(b[:,None]-K[:-1],0,np.diff(K)), S*np.tanh(b[:,None]/S)]
def stops(b,a,rising):
    return (np.minimum(R,np.maximum(-R,-np.minimum(a[:,None],R)+(b+a)[:,None])) if rising else np.maximum(-R,np.minimum(R,np.minimum(a[:,None],R)+(b-a)[:,None])))@Wgt
X=np.r_[np.c_[ramps(B),stops(B,A,True)],np.c_[ramps(B),stops(B,A,False)]]
y=np.r_[a['H_rising_A_m'],a['H_falling_A_m']]
# Train alternating samples independently per amplitude (same qualification as JA).
train=np.tile(np.arange(len(B))%2==0,2)
# measured DC branch H fit weighted by amplitude-group RMS, not near-zero H
norm=np.tile(np.array([np.sqrt(np.mean(np.r_[a['H_rising_A_m'][A==x],a['H_falling_A_m'][A==x]]**2)) for x in A]),2)
# Include virgin high flux beyond chart only to establish saturation at 1.7-1.95T.
v=np.loadtxt(P/'m6_virgin_curve.csv',delimiter=',',skiprows=1)
v=v[v[:,0]>=1.7]
V=np.c_[ramps(v[:,0]),np.minimum(v[:,0,None],R)@Wgt]
# Fit positive slopes/stop weights, plus positive linear Debye loss at 50/60 Hz.
loss=np.loadtxt(P/'m6_ac_loss.csv',delimiter=',',skiprows=1)
amp=loss[:,0]; f=np.tile([50.,60.],len(amp)); ab=np.repeat(amp,2)
target=loss[:,1:].flatten()*7650*2.20462262185
eddy=np.pi**2*.00035**2*f*f*ab*ab/(6*51e-8)
# stop-loop enclosed energy 4*w*r*(A-r)_+
W=(f[:,None]*4*R*np.maximum(ab[:,None]-R,0))@Wgt
# fit positive relaxation spectrum with known characteristic frequencies (Hz);
# P= .5*w*A^2*omega^2*tau/(1+(omega*tau)^2).
taus=1/(2*np.pi*np.geomspace(12,400,12))
omega=2*np.pi*f
D=.5*ab[:,None]**2*omega[:,None]**2*taus/(1+(omega[:,None]*taus)**2)
# Higher flux reversible wall movement also drives field-dependent eddy/excess
# dissipation: H_visc = q(B) dB/dt, q>=0 (W/m^3 loss).
# Use broad knots only, fit 50/60 measured power; not arbitrary instantaneous sqrt.
t=2*np.pi*np.arange(8192)/8192
Qknots=np.array([0,.3,.7,1.1,1.4,1.6,1.8,1.95])
Q=[]
for aa,ff in zip(ab,f):
    b=aa*np.sin(t); db=aa*2*np.pi*ff*np.cos(t)
    Q.append(np.mean(np.column_stack([np.interp(abs(b),Qknots,np.eye(len(Qknots))[j]) for j in range(len(Qknots))])*db[:,None]**2,axis=0))
Q=np.array(Q)
n1=len(K)-1+len(S);n2=len(centers);n3=len(taus);n4=len(Qknots)
def append0(x,n):return np.c_[x,np.zeros((len(x),n))]
Xd=append0(X,n3+n4);Vd=append0(V,n3+n4)
XL=np.c_[np.zeros((len(W),n1)),W,D,Q]
tl=np.repeat(np.arange(len(amp))%2==0,2)
# Same weight per aggregate data family (not 300 DC points swamping 20 loss points).
Z=np.r_[Xd[train]/norm[train,None]/np.sqrt(train.sum()),Vd/v[:,1,None]/np.sqrt(len(v)),XL[tl]/target[tl,None]/np.sqrt(tl.sum())]
z=np.r_[y[train]/norm[train]/np.sqrt(train.sum()),np.ones(len(v))/np.sqrt(len(v)),(target[tl]-eddy[tl])/target[tl]/np.sqrt(tl.sum())]
# Least-squares with scaled columns to avoid conditioning artifacts.
sc=np.maximum(np.linalg.norm(Z,axis=0),1e-14)
fit=lsq_linear(Z/sc,z,bounds=(0,np.inf),tol=1e-12,max_iter=1000,lsq_solver='exact')
p=fit.x/sc
# Partridge/Lee typical silicon-steel magnetizing current harmonic ratios
# (Audio, March 1956, Table II). Zero source impedance, flux supplied.
# Material/fixture not identified as M6 or AP2503; use as secondary data.
hf=np.array([.01,.05,.1,.3,.5,1.])
harm=np.array([[.04,np.nan],[.07,.015],[.09,.020],[.15,.025],[.20,.030],[.30,.050]])
fft=[]
for aa in hf:
    b=aa*np.sin(t); ar=np.full(len(t),aa)
    shp=np.where((np.cos(t)>=0)[:,None],stops(b,ar,True),stops(b,ar,False))
    rv=np.sign(b[:,None])*ramps(abs(b))
    inputs=append0(np.c_[rv,shp],n3+n4)
    fcoeff=np.fft.rfft(inputs,axis=0)/len(t)
    fft.append(fcoeff[[1,3,5]])
fft=np.array(fft)
# Fit magnitude ratios, not reconstructed harmonic phase. Retain positive
# coefficients and hold out alternating flux levels including 0.05,0.3,1T.
hhtrain=np.arange(len(hf))%2==0
sel=np.isfinite(harm)&hhtrain[:,None]
scaleh=np.sqrt(sel.sum())
def harmres(x):
    pp=x/sc
    z=fft@pp
    ratio=abs(z[:,1:])/np.maximum(abs(z[:,:1]),1e-9)
    return (ratio[sel]/harm[sel]-1)/scaleh
def residual(x):return np.r_[Z/sc@x-z,2*harmres(x)]
# Constrain small-signal core slope to original-inductance-compatible range
# by reporting effective gap separately; no projection on audio THD.
fit2=least_squares(residual,np.maximum(p*sc,1e-10),bounds=(0,np.inf),max_nfev=400,ftol=1e-9,xtol=1e-9,gtol=1e-9)
p=fit2.x/sc
p[p<1e-7]=0
zfft=fft@p
hpred=abs(zfft[:,1:])/np.maximum(abs(zfft[:,:1]),1e-9)
hvalid=np.isfinite(harm)&~hhtrain[:,None]
pred=Xd@p;pl=XL@p+eddy
def rel(x,y):return float(100*np.linalg.norm(x-y)/np.linalg.norm(y))
out=dict(reversible_knots_T=K.tolist(),reversible_slopes=p[:len(K)-1].tolist(), reversible_tanh_scale_T=S.tolist(), reversible_tanh_slopes_A_m_T=p[len(K)-1:n1].tolist(),stop_radii_T=R.tolist(),stop_weights_A_m_T=(Wgt@p[n1:n1+n2]).tolist(),relaxation_tau_s=taus.tolist(),relaxation_weights_A_m_T=p[n1+n2:n1+n2+n3].tolist(),viscosity_knots_T=Qknots.tolist(),viscosity_A_s_m_T=p[-n4:].tolist(),
 dc_train_rel_pct=rel(pred[train],y[train]),dc_holdout_rel_pct=rel(pred[~train],y[~train]),
 loss_train_RMS_rel_pct=float(100*np.sqrt(np.mean((pl[tl]/target[tl]-1)**2))),
 loss_holdout_RMS_rel_pct=float(100*np.sqrt(np.mean((pl[~tl]/target[~tl]-1)**2))),
 harmonic_train_rel_pct=float(100*np.sqrt(np.mean((hpred[sel]/harm[sel]-1)**2))), harmonic_holdout_rel_pct=float(100*np.sqrt(np.mean((hpred[hvalid]/harm[hvalid]-1)**2))), harmonic_rows=[dict(B_T=float(b),measured_K3_pct=100*float(h[0]),measured_K5_pct=(100*float(h[1]) if np.isfinite(h[1]) else None),predicted_K3_pct=100*float(hp[0]),predicted_K5_pct=100*float(hp[1]),train=bool(tr)) for b,h,hp,tr in zip(hf,harm,hpred,hhtrain)], dc_data=[dict(A_T=float(aa),B_T=float(bb),measured_H=float(h),predicted_H=float(hp),train=bool(tr),branch='up' if i<len(B) else 'down') for i,(aa,bb,h,hp,tr) in enumerate(zip(np.tile(A,2),np.tile(B,2),y,pred,train))],
 loss_data=[dict(B_T=float(aa),f_Hz=float(ff),measured_W_m3=float(yy),predicted_W_m3=float(pp),train=bool(tt)) for aa,ff,yy,pp,tt in zip(ab,f,target,pl,tl)])
(E/'smooth_stop_material_fit.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if k not in ('dc_data','loss_data')})
