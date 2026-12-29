"""Weighted harmonic regression on native adaptive times.
Unlike quadrature of nonuniform data, the basis Gram matrix is inverted:
a pure sine has zero harmonic leakage even on irregular grids. No trend
removal in primary result; separate drift diagnostic.
"""
import numpy as np
def fit(t,y,f,periods=3,drift=False):
    end=t[-1];start=end-periods/f
    idx=(t>start)&(t<end)
    ts=np.r_[start,t[idx],end];ys=np.r_[np.interp(start,t,y),y[idx],y[-1]]
    w=np.r_[np.diff(ts)[0]/2,(ts[2:]-ts[:-2])/2,np.diff(ts)[-1]/2]; w/=w.sum()
    x=2*np.pi*f*ts[:,None]*np.arange(1,21)[None,:]
    A=np.c_[np.ones(len(ts)),np.cos(x),np.sin(x)]
    if drift:A=np.c_[A,(ts-(start+end)/2)/(end-start)]
    Aw=A*np.sqrt(w[:,None]);yw=ys*np.sqrt(w)
    co=np.linalg.lstsq(Aw,yw,rcond=None)[0]
    z=co[1:21]-1j*co[21:41];resid=np.sqrt(np.sum(w*(ys-A@co)**2))
    return z,100*np.linalg.norm(z[1:])/abs(z[0]),float(resid),float(co[0]),float(co[-1]) if drift else None
