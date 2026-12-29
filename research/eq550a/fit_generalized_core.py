"""Generalized inverse Prandtl-Ishlinskii, positive field-dependent stop density.
The reversible term and DC loop shape are physically fitted; separate positive
viscous/relaxation losses fitted to measured M6 power. Not an EQ transfer fit.
"""
from pathlib import Path
import json,numpy as np
from scipy.optimize import least_squares
from numpy.polynomial.legendre import leggauss
P=Path(__file__).parent;E=P/'full_evidence'
old=json.loads((E/'smooth_stop_material_fit.json').read_text())
R=np.array(old['stop_radii_T']);centers=np.geomspace(.001,1.5,13)
wgt=np.exp(-.5*(np.log(R[:,None]/centers)/.48)**2);wgt/=wgt.sum(axis=0)
K=np.array(old['reversible_knots_T']);S=np.array(old['reversible_tanh_scale_T'])
Q=np.array(old['viscosity_knots_T']);T=np.array(old['relaxation_tau_s'])
G=np.array([0,.3,.55,.8,1.05,1.25,1.4,1.55,1.7,1.95])
def interp_basis(b,k):return np.column_stack([np.interp(abs(b),k,np.eye(len(k))[i]) for i in range(len(k))])
def rev(b):
    return np.sign(b[:,None])*np.c_[np.clip(abs(b[:,None])-K[:-1],0,np.diff(K)),S*np.tanh(abs(b[:,None])/S)]
def stops(b,a,up):
    return (np.where(up[:,None], np.minimum(R,np.maximum(-R,-np.minimum(a[:,None],R)+(b+a)[:,None])),np.maximum(-R,np.minimum(R,np.minimum(a[:,None],R)+(b-a)[:,None]))))@wgt
a=np.genfromtxt(P/'m6_dc_half_loops.csv',delimiter=',',names=True)
B=np.tile(a['B_T'],2); A=np.tile(a['peak_B_T'],2);up=np.arange(len(B))<len(B)//2
y=np.r_[a['H_rising_A_m'],a['H_falling_A_m']];train=np.tile(np.arange(len(B)//2)%2==0,2)
revD=rev(B);stD=stops(B,A,up);gd=interp_basis(B,G)
norm=np.array([np.sqrt(np.mean(y[A==aa]**2)) for aa in A])
# High-flux virgin points define saturation at untraced high B, not minor loops.
v=np.loadtxt(P/'m6_virgin_curve.csv',delimiter=',',skiprows=1);v=v[v[:,0]>=1.7]
vr=rev(v[:,0]);vs=np.minimum(v[:,0,None],R)@wgt;vg=interp_basis(v[:,0],G)
loss=np.loadtxt(P/'m6_ac_loss.csv',delimiter=',',skiprows=1);amp=loss[:,0];ab=np.repeat(amp,2);freq=np.tile([50.,60.],len(amp));ly=loss[:,1:].flatten()*7650*2.20462262185
lt=np.repeat(np.arange(len(amp))%2==0,2)
# Quadrature of the nonnegative DC hysteresis loop area at each amplitude.
nodes,weights=leggauss(300)
lossW=[]
for aa,ff in zip(ab,freq):
    b=aa*nodes; ar=np.full(len(b),aa)
    width=stops(b,ar,np.ones(len(b),bool))-stops(b,ar,np.zeros(len(b),bool))
    lossW.append(ff*aa*(width*weights[:,None]).T@interp_basis(b,G))
lossW=np.array(lossW)
omega=2*np.pi*freq
d=.5*ab[:,None]**2*omega[:,None]**2*T/(1+(omega[:,None]*T)**2)
eddy=np.pi**2*.00035**2*freq**2*ab**2/(6*51e-8)
t=2*np.pi*np.arange(2048)/2048
q=[]
for aa,ff in zip(ab,freq):
    b=aa*np.sin(t);db=aa*2*np.pi*ff*np.cos(t);q.append(np.mean(interp_basis(b,Q)*db[:,None]**2,axis=0))
q=np.array(q)
hf=np.array([.01,.05,.1,.3,.5,1.]);hy=np.array([[.04,np.nan],[.07,.015],[.09,.020],[.15,.025],[.20,.030],[.30,.050]])
ht=np.isfinite(hy)&(np.arange(len(hf))%2==0)[:,None];hv=np.isfinite(hy)&~ht
fr=[];fs=[]
for aa in hf:
    b=aa*np.sin(t); st=stops(b,np.full(len(b),aa),np.cos(t)>=0)
    fr.append(np.fft.rfft(rev(b),axis=0)[[1,3,5]]/len(t))
    fs.append(np.fft.rfft(st[:,:,None]*interp_basis(b,G)[:,None,:],axis=0)[[1,3,5]]/len(t))
fr=np.array(fr);fs=np.array(fs)
nr=revD.shape[1]; ns=len(centers);nt=len(T);nq=len(Q)
# Positive scaled parameters; g(B=0 and .3) fixed to 1 (normalization).
base=np.r_[old['reversible_slopes'],old['reversible_tanh_slopes_A_m_T'],np.linalg.lstsq(wgt,np.array(old['stop_weights_A_m_T']),rcond=None)[0],old['relaxation_weights_A_m_T'],old['viscosity_A_s_m_T'],np.ones(len(G)-2)]
scale=np.maximum(abs(base),np.r_[np.full(nr,10.),np.full(ns,10.),np.ones(nt),np.full(nq,.01),np.ones(len(G)-2)])
def eval_model(x):
    p=x*scale
    r=p[:nr]; w=p[nr:nr+ns]; u=p[nr+ns:nr+ns+nt]; visc=p[nr+ns+nt:nr+ns+nt+nq];g=np.r_[1,1,p[-(len(G)-2):]]
    dc=revD@r+(stD@w)*(gd@g)
    virg=vr@r+(vs@w)*(vg@g)
    lp=np.einsum('ijk,j,k->i',lossW,w,g)+d@u+q@visc+eddy
    z=fr@r+np.einsum('ijkl,k,l->ij',fs,w,g)
    hp=abs(z[:,1:])/np.maximum(abs(z[:,:1]),1e-9)
    return dc,virg,lp,hp,r,w,u,visc,g
def fun(x):
    dc,vi,lp,hp,*_,g=eval_model(x)
    return np.r_[2*(dc[train]-y[train])/norm[train]/np.sqrt(train.sum()),
       (vi/v[:,1]-1)/np.sqrt(len(v)),(lp[lt]/ly[lt]-1)/np.sqrt(lt.sum()),
       (hp[ht]/hy[ht]-1)/np.sqrt(ht.sum()),.015*np.diff(g,2)]
fit=least_squares(fun,np.maximum(base/scale,1e-9),bounds=(0,np.inf),max_nfev=600,ftol=1e-9,xtol=1e-9,gtol=1e-9)
dc,vi,lp,hp,r,w,u,visc,g=eval_model(fit.x)
o=dict(reversible_knots_T=K.tolist(),reversible_slopes=r[:len(K)-1].tolist(),reversible_tanh_scale_T=S.tolist(),reversible_tanh_slopes_A_m_T=r[len(K)-1:].tolist(),stop_radii_T=R.tolist(),stop_weights_A_m_T=(wgt@w).tolist(),field_knots_T=G.tolist(),field_multiplier=g.tolist(),relaxation_tau_s=T.tolist(),relaxation_weights_A_m_T=u.tolist(),viscosity_knots_T=Q.tolist(),viscosity_A_s_m_T=visc.tolist(),
 dc_train_rel_pct=float(100*np.linalg.norm(dc[train]-y[train])/np.linalg.norm(y[train])),dc_holdout_rel_pct=float(100*np.linalg.norm(dc[~train]-y[~train])/np.linalg.norm(y[~train])),loss_train_RMS_rel_pct=float(100*np.sqrt(np.mean((lp[lt]/ly[lt]-1)**2))),loss_holdout_RMS_rel_pct=float(100*np.sqrt(np.mean((lp[~lt]/ly[~lt]-1)**2))),harmonic_train_rel_pct=float(100*np.sqrt(np.mean((hp[ht]/hy[ht]-1)**2))),harmonic_holdout_rel_pct=float(100*np.sqrt(np.mean((hp[hv]/hy[hv]-1)**2))),harmonic_rows=[dict(B_T=float(hf[i]),K3_ref_pct=float(100*hy[i,0]),K5_ref_pct=float(100*hy[i,1]) if np.isfinite(hy[i,1]) else None,K3_mod_pct=float(100*hp[i,0]),K5_mod_pct=float(100*hp[i,1]),train=bool(i%2==0)) for i in range(len(hf))])
(E/'generalized_core_fit.json').write_text(json.dumps(o,indent=2)+'\n')
print({k:v for k,v in o.items() if k.endswith('pct') or k=='harmonic_rows'},flush=True)
