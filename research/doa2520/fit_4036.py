"""Fit a diagnostic Gummel-Poon candidate to digitized Micro Electronics curves.
Uses actual ngspice simulation at every optimizer evaluation.
No amplifier-output target or THD fitting. Not a manufacturer-authenticated card.
"""
import json,math,re,argparse
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from bench import execute,read,control,HERE
from extended_audit import CARDS_4036,audit_4036
# Approximate hand transcription from manufacturer PDF, page 2, lower graphs.
# The curves represent typical normalized gain and V curves; not samples of an API unit.
# estimated reading uncertainty +/- 0.04 normalized beta, +/- 0.02 V.
CURRENT=np.array([1,2,5,10,20,50,100,200,500,1000])*1e-3
BETA_N=np.array([.78,.85,.94,1.00,1.05,1.09,1.09,1.01,.69,.46])
VBE=np.array([.592,.610,.634,.652,.679,.711,.746,.783,.855,.950])
VBES=np.array([.601,.620,.644,.668,.692,.728,.765,.803,.884,.990])
VCES=np.array([.014,.018,.020,.027,.033,.051,.078,.120,.275,.450])
# Held-out graph points are never used by optimizer.
TRAIN=np.array([True,False,True,True,False,True,True,False,True,True])
ANCHOR_BETA_150=78.495 # MCE library baseline at 150mA, not an absolute manufacturer typical.
PARAMS=['IS','BF','IKF','ISE','NE','RE','RB','RC','BR']
START=np.array([102e-15,104,.6,126e-12,2,.0515,.206,.0206,4.])
LO=np.array([1e-16,40,.03,1e-17,1.1,.001,.001,.001,.02])
HI=np.array([1e-10,250,10,1e-7,3,1,10,1,40])
def make_card(x,cje=None):
    s=CARDS_4036['MCE']
    for k,v in zip(PARAMS,x):
        s=re.sub(r'\b'+k+r'=[^ )]+',f'{k}={v:.12g}',s)
    if cje is not None:s=re.sub(r'\bCJE=[^ )]+',f'CJE={cje:.12g}',s)
    return s
def evaluate(folder,card):
    p=folder.resolve()
    # DC sweep, separate saturation fixture with base current = 0.1 collector
    # current from current-controlled current source. Fixed 25C as pulsed data.
    deck=f"""2N4036 curve fit
.model DUT {card}
.temp 25
.options reltol=1e-8 abstol=1e-14
Vce c 0 -10
Vbe b 0 -.6
Q1 c b 0 DUT
Ics s 0 .001
Vs cs s 0
Fbs bs 0 Vs .1
Q2 cs bs 0 DUT
"""
    execute(p,deck+control('dc Vbe -.35 -1.5 -.00025\nwrdata active.dat v(b) i(Vce) i(Vbe)\ndc Ics .001 1 .001\nwrdata sat.dat v(cs) v(bs)'),timeout=20)
    a=read(p,'active.dat'); sat=read(p,'sat.dat');i=abs(a[:,2])
    vbe=np.interp(CURRENT,i,abs(a[:,1]));beta=CURRENT/np.interp(CURRENT,i,abs(a[:,3]))
    vbes=np.interp(CURRENT,sat[:,0],abs(sat[:,2]));vces=np.interp(CURRENT,sat[:,0],abs(sat[:,1]))
    ab=.15/np.interp(.15,i,abs(a[:,3]))
    return np.array([beta/beta[3],vbe,vbes,vces]),float(ab)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=HERE/'fit_evidence');a=ap.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    y=np.array([BETA_N,VBE,VBES,VCES]);scale=np.array([.04,.02,.02,.02])[:,None]
    baseline,ab=evaluate(out/'scratch',make_card(START))
    def loss(logx):
        try:
            pred,beta=evaluate(out/'scratch',make_card(np.exp(logx)))
            # A weak anchor fixes the otherwise unidentifiable absolute gain scale.
            return np.r_[((pred-y)/scale)[:,TRAIN].ravel(),(beta-ANCHOR_BETA_150)/12]
        except Exception:return np.full(4*TRAIN.sum()+1,1e3)
    fit=least_squares(loss,np.log(START),bounds=(np.log(LO),np.log(HI)),max_nfev=70,diff_step=.001,ftol=1e-5,xtol=1e-5,gtol=1e-5)
    x=np.exp(fit.x);pred,beta=evaluate(out/'scratch',make_card(x))
    # CJE is NOT measured in these plots. Render separate bounded sensitivity
    # corners (reverse junction = 30, 60, 90 pF at 0.5V). Preserve MCE VJE/MJE.
    # No corner becomes production truth based on bound alone.
    cards={}
    for pF in [30,60,90]:
        cje=pF*1e-12*(1+.5/1.1)**.5
        key=f'curve_fit_Ceb{pF}pF'
        card=make_card(x,cje); cards[key]=card
    output=dict(source='https://radio-hobby.org/uploads/datasheet/182/2n21/2n2102.pdf page 2, manufacturer graphs; visually digitized',current_mA=(CURRENT*1000).tolist(),
        metrics=['normalized_beta_at_10mA','Vbe_V','Vbe_sat_V','Vce_sat_V'],target=y.tolist(),training_mask=TRAIN.tolist(),estimated_digitization_error=scale.ravel().tolist(),
        baseline_predictions=baseline.tolist(),fit_predictions=pred.tolist(),baseline_beta150=ab,fit_beta150=beta,
        baseline_train_weighted_RMS=float(np.sqrt(np.mean((((baseline-y)/scale)[:,TRAIN])**2))),
        fit_train_weighted_RMS=float(np.sqrt(np.mean((((pred-y)/scale)[:,TRAIN])**2))),
        baseline_holdout_weighted_RMS=float(np.sqrt(np.mean((((baseline-y)/scale)[:,~TRAIN])**2))),
        fit_holdout_weighted_RMS=float(np.sqrt(np.mean((((pred-y)/scale)[:,~TRAIN])**2))),
        optimization_status=fit.message,nfev=fit.nfev,parameters=dict(zip(PARAMS,x.tolist())),cards=cards,
        limitations=['Approximate datasheet typical curves, absolute beta anchored to MCE not measured','Cje corners are sensitivity choices within an upper bound, not fitted or guaranteed typical','Dynamic, leakage, noise, thermal and switching properties not refitted or validated'])
    (out/'curve-fit.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output,indent=2),flush=True)
    checks=[]
    for name,card in cards.items():
        checks.append(audit_4036(out,name,card))
    (out/'candidate-device-audit.json').write_text(json.dumps(checks,indent=2)+'\n')
if __name__=='__main__':main()
