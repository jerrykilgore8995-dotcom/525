"""Full transistor circuit and capacitor fixtures for checkpoint 5."""
from pathlib import Path
from itertools import product
from concurrent.futures import ThreadPoolExecutor
import math,json,argparse,re
import numpy as np
from bench import header,execute,read,control,db,harmonics,HERE
from build_model import render
from ceramic_models import render_cap,geometry_thickness_mm,DATA

PROFILES=["cf-c0g-limit","cf-y5p-r700-sl-linear","cf-y5p-r700-sl",
          "cf-y5p-r1400-sl-linear","cf-y5p-r1400-sl"]

def circuit(profile,rail,gain,load,level,freq,cl=0,pair=None):
    c,_=header('10p','published',profile,25,rail,gain,load,capload=cl,level=level,freq=freq)
    if pair:
        m,_=render('10p','published',profile,25,input_pair=pair)
        c='2520 standalone verification\n'+m+c[c.index('.temp '):]
    return c

def spectrum(t, y, f):
    z,thd,res,dc=harmonics(t,y,f)
    return dict(THD_pct=float(thd),dc_V=float(dc),fundamental_Vrms=float(abs(z[0])/math.sqrt(2)),
                residual_K20plus_pct=float(100*res/(abs(z[0])/math.sqrt(2))),
                K_dBc={str(k):db(z[k-1]/z[0]) for k in range(2,21)},
                complex_K_rel={str(k):[float((z[k-1]/z[0]).real),float((z[k-1]/z[0]).imag)] for k in range(2,21)})

def tone(root,profile,rail,gain,load,level,freq,dt_us=.25,pair=None):
    label=f"{profile}_V{rail}_G{gain}_R{load}_L{level}_F{freq}_dt{dt_us}_{pair or 'base'}"
    p=root/'tone'/label
    c=circuit(profile,rail,gain,load,level,freq,pair=pair)
    # C1 terminal stress; other cap voltage stress including C2/C3.
    nodes=["v(out)","v(xamp.r2_ac,xamp.q2c)","v(xamp.q3c,xamp.q9_ac)",
           "v(xamp.q5_ac,xamp.bias_lower)","v(vp,xamp.q1c)","v(im,xamp.bias_lower)"]
    dt=min(dt_us*1e-6,1/(freq*3000)); stop=12/freq
    execute(p,c+control(f"tran {dt:.15g} {stop:.15g} {3/freq:.15g} {dt:.15g}\nwrdata w.dat "+" ".join(nodes)),timeout=180)
    w=read(p,'w.dat');t=w[:,0]
    if t[-1]<stop-1e-9 or np.any(np.diff(t)<=0): raise RuntimeError('Incomplete transient')
    s=spectrum(t,w[:,1],freq)
    cs={}
    for i,name in enumerate(['C1','C2','C3','C4','C5'],2):
        v=w[:,i]; sel=t>=t[-1]-8/freq
        # These steady-state node terminal voltages are conservative enough
        # for C1's tiny electrode R drop to verify actual field use.
        v=v[sel]; tt=t[sel]; dc=float(np.trapezoid(v,tt)/(tt[-1]-tt[0]))
        cs[name]=dict(DC_V=dc,AC_rms_V=float(math.sqrt(np.trapezoid((v-dc)**2,tt)/(tt[-1]-tt[0]))),max_abs_V=float(max(abs(v))))
    if 'y5p' in profile:
        mat='R700' if 'r700' in profile else 'R1400'
        field=cs['C1']['max_abs_V']/geometry_thickness_mm(mat,1e-9,2.5)
        if field>1000: raise RuntimeError(f'C1 outside source field range {field}')
        s['C1_field_V_per_mm']=field
    return dict(kind='tone',profile=profile,rail_V=rail,gain=gain,load_Ohm=load,level_dBu=level,freq_Hz=freq,step_us=dt*1e6,pair=pair or 'base',caps=cs,**s)

def ac(root,profile,rail,gain,cl,pair=None):
    label=f"{profile}_V{rail}_G{gain}_C{cl}_{pair or 'base'}"
    p=root/'ac'/label
    c=circuit(profile,rail,gain,600,4,1000,cl,pair=pair)
    execute(p,c+control("op\nwrdata op.dat v(out) i(Vpos) i(Vneg)\nac dec 80 20 100Meg\nwrdata ac.dat v(out)\nnoise v(out) Vin dec 80 20 30000\nsetplot noise1\nwrdata noise.dat onoise_spectrum"),timeout=90)
    op=read(p,'op.dat')[0]; a=read(p,'ac.dat'); n=read(p,'noise.dat')
    f=a[:,0]; h=a[:,1]+1j*a[:,2]; d=20*np.log10(abs(h)); ph=np.unwrap(np.angle(h))*180/math.pi
    rel=d-np.interp(1000,f,d)
    return dict(kind='ac',profile=profile,rail_V=rail,gain=gain,load_Ohm=600,load_F=cl,pair=pair or 'base',
                peak_dB=float(max(rel)),response_20k_dB=float(np.interp(20000,f,rel)),
                phase_20k_deg=float(np.interp(20000,f,ph)),noise_20_30k_uVrms=float(1e6*np.sqrt(np.trapezoid(n[:,1]**2,n[:,0]))),
                offset_mV=float(op[1]*1000),idle_pos_mA=float(-op[2]*1e3),idle_neg_mA=float(op[3]*1e3))

def step(root,profile,pair=None,method='trap'):
    p=root/'step'/f'{profile}_{pair or "base"}_{method}'
    c=circuit(profile,15,1,600,4,1000,1e-9,pair)
    c=re.sub(r'^Vin .*$', 'Vin src 0 pulse(0 .1 10u 10n 10n 30u 70u)',c,flags=re.M)
    c=c.replace('method=trap','method='+method)
    execute(p,c+control('tran 5n 75u 0 5n\nwrdata wave.dat v(out)'),timeout=90)
    w=read(p,'wave.dat');t=w[:,0];y=w[:,1]
    if t[-1]<75e-6-1e-10: raise RuntimeError('Incomplete step')
    base=np.median(y[t<9e-6]); end=np.median(y[(t>30e-6)&(t<39e-6)])
    r=y[(t>30e-6)&(t<39e-6)]; ss=y[(t>10e-6)&(t<39e-6)]
    return dict(kind='step',profile=profile,pair=pair or 'base',method=method,
                rail_V=15,gain=1,load_Ohm=600,load_F=1e-9,
                step_V=float(end-base),overshoot_pct=float((np.max(ss)-end)/.1*100),
                tail_ripple_uV=float(np.ptp(r)*1e6),
                settled=bool(np.ptp(r)<1e-4 and abs(end-base-.1)<.002))

def fixture(root,mat,cap,bias,vrms,rs,diam,nonlin=True):
    tag=f'{mat}_{cap}_{bias}_{vrms}_{rs}_{diam}_{nonlin}'
    p=root/'fixture'/tag
    parts=render_cap('Ctest','dev','0',cap,25,mat,nonlin,diam)
    freq=1000
    # Set source amplitude for approximately the requested cap RMS; separate
    # source resistance case, not a claim of precisely reproducing Bateman's
    # bias network. Bias constant from source and no hidden harmonic source.
    amp=math.sqrt(2)*vrms*math.sqrt(1+(2*math.pi*freq*cap*rs)**2)
    c=f"Capacitor fixture\nVin in 0 DC {bias} AC 1 SIN({bias} {amp:.16g} {freq})\nRs in dev {rs}\n"+'\n'.join(parts)+"\n.temp 25\n.options reltol=1e-8 abstol=1e-15 vntol=1e-10 trtol=2\n"
    # Simulate 24 ms so the lowest ~56 Hz loss mode settles; start at DC bias.
    execute(p,c+control("tran 0.25u 24m 15m 0.25u\nwrdata w.dat v(dev) v(ctest_ceramic)\nac dec 12 100 1000000\nwrdata ac.dat i(Vin) v(dev)"),timeout=100)
    w=read(p,'w.dat'); t=w[:,0]; field=None
    if mat!='SL':
        field=float(max(abs(w[:,2])))/geometry_thickness_mm(mat,cap,diam)
        if field>1000: raise RuntimeError(f'fixture outside measured field interval: {field}')
    s=spectrum(t,w[:,1],freq); a=read(p,'ac.dat')
    y=-(a[:,1]+1j*a[:,2])/(a[:,3]+1j*a[:,4])
    # Re/Im(Y) and C_eff at AC operating point from actual native SPICE.
    f=a[:,0]
    return dict(kind='fixture',material=mat,cap_pF=cap*1e12,bias_V=bias,target_Vrms=vrms,source_R=rs,diameter_mm=diam,field_peak_V_per_mm=field,nonlinear=nonlin,
                DF_1k=float(np.interp(1000,f,y.real/y.imag)),DF_1MHz=float(y[-1].real/y[-1].imag),
                capacitance_1k_pF=float(1e12*np.interp(1000,f,y.imag/(2*np.pi*f))),**s)

def run(args):
    fn, argv=args
    try: return fn(*argv)|{'status':'complete'}
    except Exception as ex: return {'kind':fn.__name__,'case':repr(argv[1:]),'status':'failed','reason':str(ex)}

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=HERE/'ceramic_evidence');p.add_argument('--workers',type=int,default=4);p.add_argument('--smoke',action='store_true');p.add_argument('--steps-only',action='store_true');a=p.parse_args()
    r=a.out.resolve();r.mkdir(parents=True,exist_ok=True)
    jobs=[]
    # First compare the exact previously reported baseline fixture.
    for profile in PROFILES:
        jobs.append((tone,(r,profile,18,2,600,17,1000)))
        jobs.append((ac,(r,profile,15,2,0)))
    if not a.smoke:
        for mat in ['R700','R1400']:
            for bias,amp,rs in [(0,2,100000),(18,2,50000),(0,5,100000),(0,5,10000),(0,0.001,100000)]:
                jobs.append((fixture,(r,mat,220e-12,bias,amp,rs,2.5)))
            for bias,amp,rs in [(0,0.001,100000),(0,1,100000),(18,2,50000)]:
                jobs.append((fixture,(r,mat,1e-9,bias,amp,rs,2.5)))
        for bias in [0,18]:
            jobs.append((fixture,(r,'SL',47e-12,bias,5,100000,2.5)))
        for profile in PROFILES:
            for freq in [100,5000,10000]:
                jobs.append((tone,(r,profile,18,2,600,17,freq)))
            for load in [600,1e9]:
                for pair in [None,'bc414c-itt-fit']:
                    jobs.append((tone,(r,profile,18,2,load,17,1000,.125,pair)))
            for g in [1,2]:
                jobs.append((ac,(r,profile,15,g,1e-9)))
    if a.steps_only:
        jobs=[(step,(r,prof,pair,method)) for prof in PROFILES
              for pair in [None,'bc414c-itt-fit'] for method in ['trap','gear']]
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        rows=[]
        for result in ex.map(run,jobs):
            rows.append(result)
            result_path=r/'results.json'
            result_path.write_text(json.dumps(rows,indent=2)+'\n')
            print({k:v for k,v in result.items() if k not in ['K_dBc','complex_K_rel','caps']},flush=True)
    if any(x['status']=='failed' for x in rows): raise SystemExit(1)
if __name__=='__main__': main()
