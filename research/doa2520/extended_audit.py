"""Original-device crosschecks and factory rated-output diagnostics.
Never choose a transistor card based on amplifier THD alone.
"""
import re,json,math,csv,argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from bench import execute,read,control,header,harmonics,db,HERE
from build_model import render,CARDS

# Unchanged historical MicroSim device cards from maker-labelled library mirrors,
# EWB512/MODELS/BJT_PNP/{MOTOROLA,NATIONL2,PHILIPS2}.LIB.
# Authorship and original measurement lot not independently authenticated.
CARDS_4036={
 'MCE':CARDS['A525_2N4036'],
 'Motorola_label':'PNP(IS=3.0597e-15 BF=47.700 VAF=100 IKF=3.5349 ISE=4.8559e-12 NE=1.4343 BR=2 VAR=100 IKR=1 ISC=30.597e-15 NC=1.5 RC=.01 CJE=2p CJC=72.874p MJC=.33333 TF=10n XTF=10 VTF=10 ITF=1 TR=666.47n)',
 'National_label':'PNP(IS=10f BF=80 VAF=100 IKF=.01 BR=2 VAR=100 IKR=.01 ISC=10f CJE=2p CJC=129.80p MJC=.33333 TF=1.4034n XTF=10 VTF=10 ITF=1 TR=10n)',
 'Philips_label':'PNP(IS=3.0597f BF=90 VAF=100 IKF=.01 BR=.1001 VAR=100 IKR=.01001 ISC=3.0597f CJE=2p CJC=2p TF=10n XTF=10 VTF=10 ITF=1 TR=10n)',
}
def audit_4036(out,key,card):
    folder=out/'devices'/key
    def case(label,body,commands):
        p=folder/label
        execute(p,f"2N4036 audit: {key}\n.model DUT {card}\n.temp 25\n.options reltol=1e-8 abstol=1e-14\n"+body+control(commands))
        return p
    targets=[.0001,.001,.005,.01,.02,.05,.1,.15,.2,.5]
    dc=[]
    for vce in [2,10]:
        p=case('dc'+str(vce),f'Vc c 0 {-vce}\nVb b 0 -.6\nQ1 c b 0 DUT\n','dc Vb -.2 -1.3 -.00025\nwrdata data.dat v(b) i(Vc) i(Vb)')
        w=read(p,'data.dat'); ic=abs(w[:,2]); ib=abs(w[:,3])
        for target in targets:
            if ic.max()<target: raise RuntimeError('DC sweep did not reach target')
            # Pulsed datasheet condition is represented by fixed 25C, not self-heated DC.
            dc.append(dict(Vce_V=vce,Ic_mA=target*1e3,Vbe_V=float(np.interp(target,ic,abs(w[:,1]))),beta=float(target/np.interp(target,ic,ib))))
    cf=[]
    for kind,measured,other,voltages in [('Ccb','c','e',[.5,1,2,5,10,20,30]),('Ceb','e','c',[.1,.5,1,2,4,5])]:
        for v in voltages:
            p=case(f'{kind}_{v}',f'Vj {measured} 0 dc {-v} ac 1\nQ1 c 0 e DUT\nRfloat {other} 0 1e15\n','ac lin 1 1Meg 1Meg\nwrdata cap.dat i(Vj)')
            z=read(p,'cap.dat')[0]
            cf.append(dict(junction=kind,bias_V=v,pF=float(abs(z[2])/(2*np.pi*1e6)*1e12)))
    fts=[]
    for mA in [1,10,50,150]:
        vbe=next(x['Vbe_V'] for x in dc if x['Ic_mA']==mA and x['Vce_V']==10)
        p=case(f'hf{mA}',f'Vc c 0 dc -10\nVb b 0 dc {-vbe:.12g} ac 1\nQ1 c b 0 DUT\n','ac dec 100 1Meg 1Gig\nwrdata data.dat i(Vc) i(Vb)')
        w=read(p,'data.dat'); h=abs((w[:,1]+1j*w[:,2])/(w[:,3]+1j*w[:,4]))
        ix=np.where(h<1)[0]
        ft=None if not len(ix) else float(w[ix[0],0]/1e6)
        fts.append(dict(Ic_mA=mA,hfe20MHz=float(np.interp(20e6,w[:,0],h)),fT_MHz=ft))
    sat=[]
    for mA in [1,10,50,150,500]:
        # Current constrained collector and base; emitter grounded, PNP currents flowing out.
        p=case(f'sat{mA}',f'Ic c 0 {mA/1000}\nIb b 0 {mA/10000}\nQ1 c b 0 DUT\n','op\nwrdata data.dat v(c) v(b)')
        w=read(p,'data.dat')[0]
        sat.append(dict(Ic_mA=mA,Vce_sat_V=abs(float(w[1])),Vbe_sat_V=abs(float(w[2]))))
    # Check only actual datasheet limits, keeping maker differences explicit.
    def d(v,i,f):return next(x[f] for x in dc if x['Vce_V']==v and x['Ic_mA']==i)
    def c(k,v):return next(x['pF'] for x in cf if x['junction']==k and x['bias_V']==v)
    s=next(x for x in sat if x['Ic_mA']==150)
    h=next(x for x in fts if x['Ic_mA']==50)
    checks={
      'Motorola_beta_0p1mA':d(10,.1,'beta')>=20,
      'Motorola_beta_150mA_10V':40<=d(10,150,'beta')<=140,
      'Motorola_beta_150mA_2V':20<=d(2,150,'beta')<=200,
      'Motorola_beta_500mA':d(10,500,'beta')>=20,
      'Motorola_Vce_sat':s['Vce_sat_V']<=.65,
      'Motorola_Vbe_sat':s['Vbe_sat_V']<=1.4,
      'Motorola_hfe20MHz':h['hfe20MHz']>=3,
      'SGS_Vbe_150mA':d(10,150,'Vbe_V')<=1.1,
      'SGS_Ceb_0p5V':c('Ceb',.5)<=90,
      'MicroElectronics_Ccb_10V':c('Ccb',10)<=30,
      'MicroElectronics_fT_50mA':h['fT_MHz'] is not None and h['fT_MHz']>=60,
    }
    return dict(card=key,dc=dc,capacitance=cf,hf=fts,saturation=sat,checks=checks,passed=sum(checks.values()),count=len(checks),
         warning='Limits from three manufacturers do not identify a specific vintage API transistor; passing them is not correlation. Very small junction capacitance is not validated by a maximum.')
def tone(out,rail,load,freq,rv,step_us=.15):
    label=f'{rail}V_{load}R_{freq}Hz_{rv}Vrms'
    folder=out/'rated_output'/label
    level=db(rv/.775)
    c,_=header('10p','published','cf-c0g-limit',25,rail,2,load,level=level,freq=freq)
    dt=min(step_us*1e-6,1/(freq*3000)); stop=12/freq
    # Low frequency cases use the same integration precision but need not write the full warm-up.
    execute(folder,c+control(f'tran {dt:.12g} {stop:.12g} {3/freq:.12g} {dt:.12g}\nwrdata wave.dat v(out) i(Vpos) i(Vneg)'),timeout=180)
    w=read(folder,'wave.dat'); t=w[:,0]; y=w[:,1]
    if t[-1]<stop-1e-9 or np.any(np.diff(t)<=0):raise RuntimeError('incomplete transient')
    z,thd,resid,dc=harmonics(t,y,freq)
    rms=abs(z[0])/math.sqrt(2)
    sel=t>=t[-1]-8/freq
    tp=t[sel]
    pos=-np.trapezoid(w[sel,2],tp)/(tp[-1]-tp[0])*1000
    neg=np.trapezoid(w[sel,3],tp)/(tp[-1]-tp[0])*1000
    return dict(kind='rated_output',rail_V=rail,load_ohm=load,freq_Hz=freq,target_Vrms=rv,actual_Vrms=rms,
         relative_output_error_dB=db(rms/rv),thd_pct=thd,residual_pct=100*resid/rms,output_power_W=rms*rms/load,
         pos_mean_mA=float(pos),neg_mean_mA=float(neg),positive_peak_V=float(y.max()),negative_peak_V=float(y.min()),
         rating_met=bool(rms>=rv*.99 and thd<=.2 and resid/rms<=.002))
def step(out,rail,gain,load,capload,amp):
    folder=out/'step'/f'{rail}V_G{gain}_{load}R_{capload}F_{amp}V'
    c,_=header('10p','published','cf-c0g-limit',25,rail,gain,load,capload)
    c=re.sub(r'^Vin .*$',f'Vin src 0 pulse(0 {amp/gain:.12g} 10u 10n 10n 30u 70u)',c,flags=re.M)
    execute(folder,c+control('tran 5n 75u 0 5n\nwrdata wave.dat v(out) v(ip)'),timeout=90)
    w=read(folder,'wave.dat');t=w[:,0]; y=w[:,1]
    baseline=float(np.mean(y[(t>8e-6)&(t<9e-6)]))
    sw=(t>=10e-6)&(t<39e-6);tt=t[sw]; yy=y[sw]-baseline
    target=float(np.mean(yy[tt>=37e-6]))
    within=abs(yy-target)<=.01*abs(target)
    ix=np.where(~within)[0]
    settle=None if len(ix) and ix[-1]==len(tt)-1 else float((tt[(ix[-1]+1) if len(ix) else 0]-10e-6)*1e6)
    start=np.where(yy>=.1*target)[0]; end=np.where(yy>=.9*target)[0]
    rise=None if not len(start) or not len(end) else float((tt[end[0]]-tt[start[0]])*1e6)
    # 10–90 mean positive slew (not peak numerical derivative).
    slew=None if rise is None or rise<=0 else .8*target/rise
    tail=yy[tt>=37e-6]; ring=float(np.ptp(tail))
    # Falling-edge recovery is characterized separately.
    fw=(t>=40.02e-6)&(t<=70e-6); ft=t[fw]; fy=y[fw]-baseline
    fi=np.where(abs(fy)>.01*abs(target))[0]
    fall_settle=None if len(fi) and fi[-1]==len(ft)-1 else float((ft[(fi[-1]+1) if len(fi) else 0]-40.02e-6)*1e6)
    return dict(kind='step',rail_V=rail,gain=gain,load_Ohm=load,load_F=capload,commanded_step_V=amp,actual_step_V=target,
     overshoot_pct=float(100*(max(yy)-target)/abs(target)),rise_10_90_us=rise,mean_slew_V_per_us=slew,
     settle_1pct_us=settle,fall_settle_1pct_us=fall_settle,tail_ripple_V=ring,
     settled=bool(settle is not None and fall_settle is not None and abs(target/amp-1)<.01 and ring<abs(target)*.002))
def dc_and_ac(out,rail,load,gain):
    folder=out/'dcac'/f'{rail}V_{load}R_G{gain}'
    c,_=header('10p','published','cf-c0g-limit',25,rail,gain,load)
    execute(folder,c+control('op\nwrdata op.dat v(out) v(ip) v(im) i(Vin) i(Vpos) i(Vneg)\nac dec 60 1 100Meg\nwrdata gain.dat v(out) v(ip) v(im) i(Vin)'))
    op=read(folder,'op.dat')[0]; w=read(folder,'gain.dat');f=w[:,0]
    z=lambda i:w[:,i]+1j*w[:,i+1]
    ao=z(1)/(z(3)-z(5))
    # ratio of amplifier output and its actual differential AC voltage in closed loop.
    # no feedback interruption, no claim of independently measured loop return.
    zin=-z(3)/z(7); h=z(1)
    gbase=float(abs(h[0]))
    return dict(kind='dcac',rail_V=rail,load_Ohm=load,gain=gain,dc_offset_mV=float(op[1]*1e3),
      input_bias_nA=float(-op[4]*1e9),pos_idle_mA=float(-op[5]*1e3),neg_idle_mA=float(op[6]*1e3),
      differential_gain_1Hz_dB=db(ao[0]),input_impedance_closed_loop_1Hz_Ohm=float(abs(zin[0])),
      closed_loop_peak_dB=float(np.max(20*np.log10(abs(h)/gbase))),
      phase_20k_deg=float(np.interp(20e3,f,np.unwrap(np.angle(h))*180/np.pi)))
def run():
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=HERE/'extended_evidence');a.add_argument('--workers',type=int,default=4);a=a.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    jobs=[(audit_4036,(out,key,card)) for key,card in CARDS_4036.items()]
    for rail,rv in [(15,7.75),(20,11)]:
        for load in [75,600,10000]:
            for f in [1000,5000,10000,20000]:jobs.append((tone,(out,rail,load,f,rv)))
            for g in [1,2,10]:jobs.append((dc_and_ac,(out,rail,load,g)))
        for g in [1,2,10]:
            for load,cf in [(75,0),(600,0),(600,1e-9)]:
                for amp in [.1,5]:jobs.append((step,(out,rail,g,load,cf,amp)))
    def runone(job):
        fn,args=job
        try:return fn(*args)|{'status':'complete'}
        except Exception as e:return {'kind':fn.__name__,'case':repr(args[1:]),'status':'failed','error':str(e)}
    rows=[]
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(runone,jobs):
            rows.append(r)
            (out/'extended-results.json').write_text(json.dumps(rows,indent=2)+'\n')
            print(json.dumps({k:v for k,v in r.items() if k not in ['dc','capacitance','hf','saturation']}),flush=True)
    for kind in ['rated_output','step','dcac']:
        rr=[r for r in rows if r.get('kind')==kind]
        if not rr:continue
        with (out/f'{kind}.csv').open('w') as f:
            wr=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rr for k in r)));wr.writeheader();wr.writerows(rr)
if __name__=='__main__':run()
