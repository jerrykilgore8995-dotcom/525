"""Queued 2N5087 noise extraction from actual onsemi graph estimates.
Fit RB/KF/AF using ngspice noise, not arbitrary signal coloring.
Does not install a card or change the reference.
"""
import re,json,math
import numpy as np
from scipy.optimize import least_squares
from build_model import render
from fit_bc414c import modify
from bench import HERE,execute,read,control
ROOT=HERE/'checkpoint4_5087_evidence'
D=json.loads((HERE/'checkpoint4/analytical-results.json').read_text())['PNP_2N5087_noise']
RAW=re.search(r'(?im)^\.model A525_2N5087 (NPN|PNP)[^\n]*(?:\n\+[^\n]*)*',render()[0]).group(0).split(' ',2)[2].replace('\n+',' ')
K=1.380649e-23;T=298.15
ICS=np.array([r['Ic_A'] for r in D['rows']])
def dc(card,folder):
    deck=f"""2N5087 DC sweep
.model DUT {card}
.temp 25
Vce c 0 -5
Vbe b 0 -.6
Q1 c b 0 DUT
"""
    execute(folder,deck+control('dc Vbe -.25 -1.05 -.0002\nwrdata dc.dat v(b) i(Vce) i(Vbe)'))
    w=read(folder,'dc.dat');ic=abs(w[:,2]);ib=abs(w[:,3])
    # Ensure interpolation region is monotonic and covers required currents.
    if np.any(np.diff(ic)<0) or ic[-1]<max(ICS):raise RuntimeError('invalid DC sweep')
    return np.interp(ICS,ic,abs(w[:,1])),np.interp(ICS,ic,ib)
def spectrum(card,folder,vbe,ib,rs):
    bias=-vbe-rs*ib
    source=f'Vin src 0 dc {bias:.14g} ac 1\nRs src b {rs:.14g}' if rs else f'Vin b 0 dc {bias:.14g} ac 1'
    deck=f"""2N5087 PNP noise fixture
.model DUT {card}
.temp 25
{source}
Vce c0 0 -5
Vs c0 c 0
Q1 c b 0 DUT
Hout out 0 Vs 1000
"""
    execute(folder,deck+control('noise v(out) Vin dec 20 10 10000\nsetplot noise1\nwrdata noise.dat inoise_spectrum'))
    a=read(folder,'noise.dat')
    return a[[0,-1],1]**2
def evaluate(card,folder):
    bv,ib=dc(card,folder/'dc');res=[]
    for i,(v,b) in enumerate(zip(bv,ib)):
        z=spectrum(card,folder/f'{i}_zeroRs',v,b,0)
        rs=1e6;large=spectrum(card,folder/f'{i}_largeRs',v,b,rs)
        # Equivalent input current estimate assumes uncorrelated noise,
        # same convention as datasheet figure's noise-factor approximation.
        current=np.sqrt(np.maximum(0,large-z-4*K*T*rs))/rs
        res.append([math.sqrt(z[-1])*1e9,current[0]*1e12,current[-1]*1e12])
    return np.array(res)
def main():
    ROOT.mkdir(exist_ok=True)
    target=np.array([[r['en_10k_nV'],r['in_10Hz_pA'],r['in_10kHz_pA']] for r in D['rows']])
    base=evaluate(RAW,ROOT/'baseline')
    # Hold current 30 and 300 microampere out of fit, check interpolation.
    train=np.array([True,False,True,False,True]);seed=np.log([200,1.9e-14,1.35])
    def card(x):return modify(RAW,**dict(zip(['RB','KF','AF'],np.exp(x))))
    def loss(x):
        try:
            y=evaluate(card(x),ROOT/'scratch')
            return np.r_[(np.log(np.maximum(y,1e-12)/target)[train]).ravel(),.1*(x-seed)]
        except Exception:return np.full(12,1e3)
    f=least_squares(loss,seed,bounds=(np.log([1,1e-19,.7]),np.log([1000,1e-7,2.])),diff_step=.003,max_nfev=40)
    cc=card(f.x);y=evaluate(cc,ROOT/'candidate');v,b=dc(cc,ROOT/'candidate_dc')
    pred=dict(status='diagnostic',raw_card=RAW,candidate=cc,Ic_A=ICS.tolist(),
              targets=target.tolist(),metrics=['en_10k_nV','in_10Hz_pA','in_10kHz_pA'],
              raw=base.tolist(),fit=y.tolist(),beta=(ICS/b).tolist(),Vbe=v.tolist(),train_mask=train.tolist(),
              optimizer=str(f.message),limitations=['Approximate curves of modern device, no original vintage lot validation.',
              'Use proper fT at 0.5mA, Ccb, Vbe and saturation tests before full circuit A/B.',
              'Correlated noise not extracted; no candidate is automatically approved.'])
    (ROOT/'result.json').write_text(json.dumps(pred,indent=2)+'\n')
if __name__=='__main__':main()
