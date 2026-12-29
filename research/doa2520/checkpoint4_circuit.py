"""Queued full-circuit verification. Uses original reference network, real ngspice.
No new circuit results exist until this program runs. 47pF placement from redraw;
10pF placement is a separate DIY-based diagnostic, not authenticated original.
"""
import json,math,re,argparse
import numpy as np
from bench import HERE,header,execute,read,control,db
from checkpoint4_passives import c0g_parts
ROOT=HERE/'checkpoint4_circuit_evidence'
OLD=json.loads((HERE/'checkpoint3/bc414c-fit.json').read_text())['fit_card']
def circuit(card,rail,gain,load,cap,level,topology='10p',c5_node=None,c5_pF=None,loss=False):
    # Ideal reference capacitor branches for clean A/B. The existing
    # cf-c0g-limit case is a separate constant-ESR diagnostic.
    c,_=header(topology,'published','ideal',25,rail,gain,load,cap,level=level,freq=1000)
    c=re.sub(r'(?im)^\.model A525_MATCH_N [^\n]*(?:\n\+[^\n]*)*','.model A525_MATCH_N '+card,c)
    if c5_node is not None:
        if c5_node not in ('im','q2c') or c5_pF not in (10,47):raise ValueError('explicit variants only')
        c=re.sub(r'(?m)^C5 [^\n]+$',f'C5 {c5_node} bias_lower {c5_pF}p',c)
    if loss:
        # No invented dielectric coefficient. Actual high-frequency behavior
        # past the measured 1MHz loss curve is not authenticated.
        def replace(m):return c0g_parts(m.group(1),m.group(2),m.group(3),float(m.group(4))*1e-12)
        c=re.sub(r'(?m)^(C[1-5]) (\S+) (\S+) ([\d.]+)p$',replace,c)
    return c
def analyze_tone(t,y,f=1000,periods=8,max_h=30):
    end=t[-1];start=end-periods/f
    m=(t>start)&(t<end);ts=np.r_[start,t[m],end];ys=np.r_[np.interp(start,t,y),y[m],y[-1]]
    w=np.r_[np.diff(ts)[0]/2,(ts[2:]-ts[:-2])/2,np.diff(ts)[-1]/2]
    mean=np.sum(w*ys)/(end-start)
    z=np.array([2*np.sum(w*(ys-mean)*np.exp(-2j*np.pi*k*f*ts))/(end-start) for k in range(1,max_h+1)])
    rms=abs(z[0])/math.sqrt(2);harm=math.sqrt(np.sum(abs(z[1:])**2)/2)
    return rms,harm,z
def matched(card,gain,load,level,loss,dt):
    folder=ROOT/f'tone_g{gain}_R{load}_L{level}_loss{loss}_dt{dt}'
    c=circuit(card,18,gain,load,0,level,loss=loss)
    execute(folder,c+control(f'tran {dt}n 12m 3m {dt}n\nwrdata tone.dat v(out)\nnoise v(out) Vin dec 100 10 30000\nsetplot noise1\nwrdata noise.dat onoise_spectrum'),timeout=120)
    a=read(folder,'tone.dat')
    if a[-1,0]<.012-1e-9:raise RuntimeError('incomplete tone')
    rms,harm,z=analyze_tone(a[:,0],a[:,1])
    n=read(folder,'noise.dat');noise=math.sqrt(np.trapezoid(n[:,1]**2,n[:,0]))
    return dict(kind='THD_noise_comparison',gain=gain,load_Ohm=load,level_dBu=level,loss_proxy=loss,dt_ns=dt,
        output_Vrms=rms,THD_2_to_30_pct=100*harm/rms,native_noise_10Hz_30kHz_uVrms=noise*1e6,
        model_RSS_THD_plus_native_noise_pct=100*math.hypot(harm,noise)/rms,
        K2_dBc=db(z[1]/z[0]),K3_dBc=db(z[2]/z[0]),
        caveat='No analyzer floor, unknown original bench gain/low cutoff, unmodeled flicker/CF excess; not an exact THD+N fixture.')
def stability(card,rail,gain,load,cap,node,pf,loss,method):
    folder=ROOT/f'step_{rail}_{gain}_{load}_{cap}_{node}_{pf}_{loss}_{method}'
    c=circuit(card,rail,gain,load,cap,4,c5_node=node,c5_pF=pf,loss=loss)
    # voltage feedback injection diagnostic, high-input-impedance approximation
    # (not a formal double-injection return ratio). DC loop remains closed.
    q=re.sub(r'(?m)^Vin .*$', 'Vin src 0 dc 0 ac 0',c)
    if gain==1:q=q.replace('Vfb out im 0','Vfb fb im 0')
    else:q=re.sub(r'(?m)^Rf out im ', 'Rf fb im ',q)
    q+='Vloop fb out dc 0 ac 1\n'
    execute(folder/'loop',q+control('ac dec 100 10 100Meg\nwrdata loop.dat v(out) v(fb)'))
    a=read(folder/'loop','loop.dat');f=a[:,0];T=-(a[:,1]+1j*a[:,2])/(a[:,3]+1j*a[:,4]);mag=20*np.log10(abs(T));ph=np.unwrap(np.angle(T))*180/np.pi
    crossings=[]
    for k in np.where((mag[:-1]>=0)&(mag[1:]<0))[0]:
        w=mag[k]/(mag[k]-mag[k+1]);crossings.append(dict(Hz=float(np.exp((1-w)*np.log(f[k])+w*np.log(f[k+1]))),phase_deg=float((1-w)*ph[k]+w*ph[k+1])))
    c=re.sub(r'(?m)^Vin .*$',f'Vin src 0 pulse(0 {0.1/gain} 10u 10n 10n 30u 70u)',c).replace('method=trap','method='+method)
    execute(folder,c+control('tran 5n 75u 0 5n\nwrdata step.dat v(out)'),timeout=90)
    a=read(folder,'step.dat');t=a[:,0];y=a[:,1];dc=np.median(y[t<9e-6]);end=np.median(y[(t>30e-6)&(t<39e-6)]);yy=y[(t>10e-6)&(t<39e-6)]
    tail=np.ptp(y[(t>30e-6)&(t<39e-6)])
    return dict(kind='stability',rail=rail,gain=gain,load_Ohm=load,cap_F=cap,C5_node=node,C5_pF=pf,
        loss_proxy=loss,method=method,step_V=float(end-dc),overshoot_pct=float((np.max(yy)-end)/.1*100),
        tail_uV=float(tail*1e6),settles=bool(tail<1e-4 and abs(end-dc-.1)<.002),voltage_injection_crossings=crossings)
def main():
    p=argparse.ArgumentParser();p.add_argument('--fit-index',type=int);p.add_argument('--quick',action='store_true');a=p.parse_args()
    ROOT.mkdir(exist_ok=True);card=OLD
    if a.fit_index is not None:
        c=json.loads((HERE/'checkpoint4_hre_evidence/results.json').read_text())['results'][a.fit_index]
        if not c['eligible_for_further_test']:raise ValueError('fit screen failed')
        card=c['card']
    rows=[]
    def run(fn,*args):
        try:r=fn(card,*args)|{'status':'complete'}
        except Exception as e:r=dict(kind=fn.__name__,args=repr(args),status='failed',reason=str(e))
        rows.append(r);(ROOT/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
    for gain in (1,2):
        for load in (600,1e9):
            for level in (4,17):
                for loss in (False,True):
                    run(matched,gain,load,level,loss,250)
                    if level==17 and not a.quick:run(matched,gain,load,level,loss,125)
    for node in ('im','q2c'):
        for pf in (10,47):
            for rail in ((15,16) if a.quick else (15,16,20)):
                for gain in ((1,) if a.quick else (1,2)):
                    for cap in ((0,1e-9) if a.quick else (0,100e-12,1e-9)):
                        for loss in (False,True):
                            run(stability,rail,gain,600,cap,node,pf,loss,'trap')
                            if cap==1e-9 and not a.quick:run(stability,rail,gain,600,cap,node,pf,loss,'gear')
if __name__=='__main__':main()
