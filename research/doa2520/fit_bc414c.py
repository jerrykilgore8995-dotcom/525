"""Calibrate BC550C-derived Gummel-Poon card to 1972 ITT BC414C data.
No 2520 response or harmonic targets are used. Typical points are not a
specimen; retained/unidentified parameters are documented in checkpoint3.
"""
import json,math,re
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares,brentq
from bench import execute,read,control,HERE
ROOT=HERE/'bc414c_evidence'
# Philips-labelled model, archived third-party transcription; LTspice-only
# NK and metadata removed. Explicit RB is a sensitivity assumption (10 ohm).
RAW='NPN(IS=7.049f XTI=3 EG=1.11 VAF=23.89 BF=493.2 ISE=99.2f NE=1.829 IKF=.1542 XTB=1.5 BR=2.886 ISC=7.371p NC=1.508 IKR=5.426 RC=1.175 CJC=5.5p MJC=.3132 VJC=.4924 FC=.5 CJE=11.5p MJE=.6558 VJE=.5 TR=10n TF=420.3p ITF=1.374 XTF=39.42 VTF=10 RB=10 RE=.05)'
TARGET={'beta_10u':270,'beta_2m':500,'vbe_10u':.52,'vbe_100u':.55,'vbe_2m':.62,'vcesat_10m':.075,'vcesat_100m':.25,'vbesat_100m':.9,'hfe':600,'hie_ohm':8700,'hoe_S':60e-6,'hre':3e-4,'Ccb_F':2.5e-12,'f_times_hfe_Hz':250e6}
KEYS=['IS','BF','ISE','NE','IKF','BR','RC','VAF','RE']
START=np.array([7.049e-15,493.2,99.2e-15,1.829,.1542,2.886,1.175,23.89,.05])
LO=np.array([1e-17,380,1e-17,1.1,.01,.03,.03,10,.005])
HI=np.array([1e-12,1500,1e-10,3,2,50,5,150,2])
def modify(card,**kw):
    for k,v in kw.items():
        pattern=r'(?i)\b'+k+r'=[^ )]+'
        if re.search(pattern,card):card=re.sub(pattern,f'{k}={v:.12g}',card)
        else:card=card[:-1]+f' {k}={v:.12g})'
    return card
def dc(card,folder):
    deck=f"""BC414C DC fixtures
.model DUT {card}
.temp 25
.options reltol=1e-8 abstol=1e-15
Vce c 0 5
Vbe b 0 .6
Q1 c b 0 DUT
Ics10 0 s10 .01
Vs10 s10 c10 0
Fbs10 0 b10 Vs10 .05
Q10 c10 b10 0 DUT
Ics100 0 s100 .1
Vs100 s100 c100 0
Fbs100 0 b100 Vs100 .05
Q100 c100 b100 0 DUT
"""
    execute(folder,deck+control('dc Vbe .3 1.15 .0002\nwrdata active.dat v(b) i(Vce) i(Vbe)\nop\nwrdata sat.dat v(c10) v(c100) v(b100)'))
    a=read(folder,'active.dat');s=read(folder,'sat.dat')[0,1:]
    i=-a[:,2];ib=-a[:,3];q=np.array([1e-5,1e-4,.0002,.002,.01])
    bv=np.interp(q,i,a[:,1]);beta=q/np.interp(q,i,ib)
    return dict(beta_10u=beta[0],beta_2m=beta[3],vbe_10u=bv[0],vbe_100u=bv[1],vbe_2m=bv[3],vcesat_10m=s[0],vcesat_100m=s[1],vbesat_100m=s[2]),bv,beta
def ac(card,folder,bv):
    deck=f"""BC414C small-signal fixtures
.model DUT {card}
.temp 25
.options reltol=1e-8 abstol=1e-15
Vb1 b1 0 dc {bv[3]} ac 1
Vc1 c1 0 dc 5 ac 0
Q1 c1 b1 0 DUT
Vb2 b2 0 dc {bv[3]} ac 0
Vc2 c2 0 dc 5 ac 1
Q2 c2 b2 0 DUT
Vb3 b3 0 dc {bv[4]} ac 1
Vc3 c3 0 dc 5 ac 0
Q3 c3 b3 0 DUT
Vcb cb 0 dc 10 ac 1
Vbb bb 0 0
Qcb cb bb ee DUT
Ree ee 0 1e12
"""
    execute(folder,deck+control('ac lin 1 1k 1k\nwrdata h.dat i(Vb1) i(Vc1) i(Vb2) i(Vc2)\nac lin 1 100Meg 100Meg\nwrdata ft.dat i(Vb3) i(Vc3)\nac lin 1 1Meg 1Meg\nwrdata c.dat i(Vcb)'))
    a=read(folder,'h.dat')[0,1:];y=-(a[::2]+1j*a[1::2]);y11,y21,y12,y22=y
    a=read(folder,'ft.dat')[0,1:];z=a[::2]+1j*a[1::2]
    a=read(folder,'c.dat')[0]
    return dict(hfe=abs(y21/y11),hie_ohm=abs(1/y11),hoe_S=(y22-y21*y12/y11).real,hre=abs(-y12/y11),Ccb_F=-a[2]/(2*np.pi*1e6),f_times_hfe_Hz=1e8*abs(z[1]/z[0]))
def noise(card,folder,bv,bet):
    deck=f"""BC414C input-referred noise, source included
.model DUT {card}
.temp 25
.options reltol=1e-8 abstol=1e-15
Vin src 0 dc {bv[2]+2000*.0002/bet[2]} ac 1
Rs src b 2000
Vce c0 0 5
Vsense c0 c 0
Q1 c b 0 DUT
Hout out 0 Vsense 1000
"""
    execute(folder,deck+control('noise v(out) Vin dec 100 10 15000\nsetplot noise1\nwrdata noise.dat inoise_spectrum\n'))
    a=read(folder,'noise.dat');f=a[:,0];psd=a[:,1]**2
    thermal=4*1.380649e-23*298.15*2000
    def integrate(lo,hi):
        m=(f>lo)&(f<hi);x=np.r_[lo,f[m],hi];return np.trapezoid(np.interp(x,f,psd),x)
    return dict(NF_30Hz_15kHz_dB=10*math.log10(integrate(30,15000)/(thermal*(15000-30))),noise_10_50Hz_total_uV=1e6*math.sqrt(integrate(10,50)),noise_10_50Hz_excess_over_Rs_uV=1e6*math.sqrt(max(0,integrate(10,50)-thermal*40)))
def main():
    ROOT.mkdir(exist_ok=True);out=HERE/'checkpoint3'
    base,bv,bet=dc(RAW,ROOT/'raw_dc');base.update(ac(RAW,ROOT/'raw_ac',bv));base.update(noise(RAW,ROOT/'raw_noise',bv,bet))
    print('raw',base,flush=True)
    train=['beta_10u','beta_2m','vbe_10u','vbe_2m','vcesat_10m','vcesat_100m','hoe_S','hfe','vbesat_100m']
    scales=np.array([20,30,.015,.015,.020,.04,10e-6,35,.025])
    def loss(x):
        try:
            card=modify(RAW,**dict(zip(KEYS,np.exp(x))))
            d,v,_=dc(card,ROOT/'scratch_dc');d.update(ac(card,ROOT/'scratch_ac',v))
            return np.r_[[(d[k]-TARGET[k])/s for k,s in zip(train,scales)],.12*(x-np.log(START))]
        except Exception as e: print('fit failure',str(e),flush=True);return np.full(len(train)+len(KEYS),1e3)
    fit=least_squares(loss,np.log(START),bounds=(np.log(LO),np.log(HI)),diff_step=.002,max_nfev=60)
    fitcard=modify(RAW,**dict(zip(KEYS,np.exp(fit.x))))
    d,v,bet=dc(fitcard,ROOT/'fit_dc');d.update(ac(fitcard,ROOT/'fit_ac',v))
    fitcard=modify(fitcard,CJC=5.5e-12*TARGET['Ccb_F']/d['Ccb_F'])
    def ft(logtf):
        return ac(modify(fitcard,TF=math.exp(logtf)),ROOT/'scratch_ac',v)['f_times_hfe_Hz']/250e6-1
    tf=math.exp(brentq(ft,math.log(1e-12),math.log(10e-9)))
    fitcard=modify(fitcard,TF=tf)
    d,v,bet=dc(fitcard,ROOT/'final_dc');d.update(ac(fitcard,ROOT/'final_ac',v));d.update(noise(fitcard,ROOT/'final_noise',v,bet))
    # Sweep base resistance & flicker as bounded diagnostics; no fit to upper limits.
    noise_sensitivity=[]
    for rb,kf in [(1,0),(10,0),(50,0),(10,1e-16),(10,1e-15)]:
        cc=modify(fitcard,RB=rb,KF=kf,AF=1)
        noise_sensitivity.append(dict(RB_ohm=rb,KF=kf,**noise(cc,ROOT/f'noise_{rb}_{kf}',v,bet)))
    result=dict(source='ITT 1972 Transistors, printed pp 64–65, https://bitsavers.trailing-edge.com/components/itt/_dataBooks/1972_ITT_Transistors.pdf',target=TARGET,raw_card=RAW,fit_card=fitcard,raw_predictions=base,fit_predictions=d,dc_training=train,dynamic_training=['Ccb_F','f_times_hfe_Hz'],holdout=['vbe_100u','hie_ohm','hre'],objective_weighted_rms=float(np.sqrt(np.mean(fit.fun[:len(train)]**2))),optimizer=str(fit.message),nfev=fit.nfev,noise_sensitivity=noise_sensitivity,limitations=['Typical table points only: legacy graph screenshots inaccessible; no invented curve points.','BC550C-derived CJE, transit charge dependence, temperature coefficients, reverse parameters retained unless listed.','RB=10 ohm diagnostic assumption; RE fitted to saturation voltage; initial RE=0.05 ohm; no measured flicker parameter. KF=0 nominal means uncharacterized excess noise, not proof of absence.','Avalanche and electrothermal tracking not validated. ITT limits are not typical values.','No amplifier target in fit.'])
    (out/'bc414c-fit.json').write_text(json.dumps(result,indent=2)+'\n')
    (out/'bc414c-candidate.lib').write_text('* BC414C diagnostic candidate; not authenticated manufacturer model\n.model BC414C_ITT_FIT '+fitcard+'\n')
    print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
