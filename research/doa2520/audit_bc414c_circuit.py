"""Compare input-transistor candidates in unchanged nine-BJT 2520 circuit."""
import json,re,math
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from bench import execute,read,control,header,harmonics,db,HERE
from fit_bc414c import modify
OUT=HERE/'bc414c_circuit_evidence'
def render(key,card,rail=15,gain=2,load=600,cap=0,level=4,freq=1000,mode='signal',temp=25):
    c,_=header('10p','published','cf-c0g-limit',temp,rail,gain,load,cap,level=level,freq=freq,mode=mode)
    if card:
        c=re.sub(r'(?im)^\.model A525_MATCH_N [^\n]*(?:\n\+[^\n]*)*','.model A525_MATCH_N '+card,c)
        if key=='fit_mismatch':
            # Total 1% BF mismatch, 0.2mV Vbe separation at 25C. A sensitivity
            # case only; pairing spec for vintage sample is not known.
            bf=float(re.search(r'\bBF=([^ )]+)',card).group(1))
            iss=float(re.search(r'\bIS=([^ )]+)',card).group(1))
            a=modify(card,BF=bf*1.005,IS=iss*math.exp(.0001/.0256926))
            b=modify(card,BF=bf*.995,IS=iss*math.exp(-.0001/.0256926))
            c=c.replace('.model A525_MATCH_N '+card,'.model A525_Q1 '+a+'\n.model A525_Q2 '+b)
            c=c.replace('Q1 q1c ip tail A525_MATCH_N','Q1 q1c ip tail A525_Q1').replace('Q2 q2c im tail A525_MATCH_N','Q2 q2c im tail A525_Q2')
    return c
def small(key,card,rail,gain,load,cap,temp):
    p=OUT/f'ac_{key}_{rail}_{gain}_{load}_{cap}_{temp}'
    c=render(key,card,rail,gain,load,cap,temp=temp)
    execute(p,c+control('op\nwrdata op.dat v(out) i(Vpos) i(Vneg) v(xamp.tail) v(xamp.q1c) v(xamp.q2c) v(ip) v(im)\nac dec 60 20 100Meg\nwrdata ac.dat v(out)\nnoise v(out) Vin dec 60 20 20000\nsetplot noise1\nwrdata noise.dat inoise_spectrum onoise_spectrum'))
    op=read(p,'op.dat')[0,1:];a=read(p,'ac.dat');f=a[:,0];h=a[:,1]+1j*a[:,2];g=np.interp(1e3,f,abs(h));phase=np.unwrap(np.angle(h))*180/np.pi;inband=f<=20000
    n=read(p,'noise.dat')
    # R1 is 150k at nominal temp; carbon-film corner changes its value.
    r1=150e3*(1-850e-6*(temp-25))
    return dict(kind='ac_noise',variant=key,rail_V=rail,gain=gain,load_Ohm=load,cap_F=cap,temp_C=temp,offset_mV=op[0]*1e3,rail_plus_mA=-op[1]*1e3,rail_minus_mA=op[2]*1e3,pair_tail_uA=(op[3]+rail)/r1*1e6,pair_Vbe_mV=[(op[6]-op[3])*1e3,(op[7]-op[3])*1e3],collector_V=[op[4],op[5]],gain_1k_dB=db(g),phase_20k_deg=float(np.interp(20000,f,phase)),audio_flatness_dB=float(np.max(abs(20*np.log10(abs(h[inband])/g)))),peak_dB=float(np.max(20*np.log10(abs(h)/g))),input_noise_uVrms=1e6*math.sqrt(np.trapezoid(n[:,1]**2,n[:,0])),output_noise_uVrms=1e6*math.sqrt(np.trapezoid(n[:,2]**2,n[:,0])))
def tone(key,card,load,level,freq,dtmult=1):
    p=OUT/f'tone_{key}_{load}_{level}_{freq}_{dtmult}';c=render(key,card,load=load,level=level,freq=freq)
    dt=dtmult*min(1/(freq*3000),.3e-6 if freq>=1000 else 1e-6);stop=12/freq
    execute(p,c+control(f'tran {dt:.15g} {stop:.15g} {3/freq:.15g} {dt:.15g}\nwrdata wave.dat v(out) v(ip)'),timeout=90)
    w=read(p,'wave.dat')
    if w[-1,0]<stop-1e-9:raise RuntimeError('incomplete transient')
    z,thd,resid,dc=harmonics(w[:,0],w[:,1],freq);zin,*_=harmonics(w[:,0],w[:,2],freq)
    return dict(kind='tone',variant=key,rail_V=15,load_Ohm=load,level_dBu=level,freq_Hz=freq,dt_ns=dt*1e9,actual_out_dBu=db(abs(z[0])/math.sqrt(2)/.775),phase_deg=float(np.angle(z[0]/zin[0],deg=True)),THD_pct=thd,residual_pct=resid/(abs(z[0])/math.sqrt(2))*100,offset_mV=dc*1e3,**{f'K{k}_dBc':db(z[k-1]/z[0]) for k in range(2,21)})
def step(key,card,rail,load,cap,method='trap'):
    p=OUT/f'step_{key}_{rail}_{load}_{cap}_{method}';c=render(key,card,rail,1,load,cap)
    c=re.sub(r'^Vin .*$', 'Vin src 0 pulse(0 .1 10u 10n 10n 30u 70u)',c,flags=re.M).replace('method=trap','method='+method)
    execute(p,c+control('tran 5n 75u 0 5n\nwrdata wave.dat v(out)'),timeout=90)
    w=read(p,'wave.dat');t=w[:,0];y=w[:,1];base=np.median(y[t<9e-6]);end=np.median(y[(t>30e-6)&(t<39e-6)]);r=y[(t>30e-6)&(t<39e-6)];s=y[(t>10e-6)&(t<39e-6)]
    return dict(kind='step',variant=key,rail_V=rail,load_Ohm=load,cap_F=cap,method=method,step_V=float(end-base),overshoot_pct=float((np.max(s)-end)/.1*100),tail_ripple_uV=float(np.ptp(r)*1e6),settled=bool(np.ptp(r)<1e-4 and abs(end-base-.1)<.002))
def main():
    OUT.mkdir(exist_ok=True);fit=json.loads((HERE/'checkpoint3/bc414c-fit.json').read_text());variants={'baseline':None,'raw_BC550C':fit['raw_card'],'fit_BC414C':fit['fit_card'],'fit_mismatch':fit['fit_card']}
    jobs=[]
    for k,c in variants.items():
        for rail,g,load,cap,temp in [(15,2,600,0,25),(15,1,600,1e-9,25),(15,2,75,0,25),(15,2,10000,0,25),(16,2,600,0,25),(15,2,600,0,0),(15,2,600,0,50)]:jobs.append((small,(k,c,rail,g,load,cap,temp)))
        for load,level,f in [(600,4,1000),(600,17,1000),(600,20,1000),(600,17,100),(600,17,10000),(600,17,20000),(75,17,1000),(10000,17,1000)]:jobs.append((tone,(k,c,load,level,f)))
        for rail,load,cap in [(15,600,0),(15,600,100e-12),(15,600,1e-9),(16,600,1e-9)]:jobs.append((step,(k,c,rail,load,cap)))
        jobs.append((step,(k,c,15,600,1e-9,'gear')))
        jobs.append((tone,(k,c,600,17,1000,.5)))
    def run(job):
        fn,args=job
        try:return fn(*args)|{'status':'complete'}
        except Exception as e:return dict(kind=fn.__name__,variant=args[0],case=str(args[2:]),status='failed',reason=str(e))
    result=[]
    with ThreadPoolExecutor(max_workers=5) as ex:
        for item in ex.map(run,jobs):
            result.append(item);print(json.dumps(item),flush=True)
            (HERE/'checkpoint3/circuit-results.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
