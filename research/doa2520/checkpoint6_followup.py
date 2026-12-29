"""Compare physical compensation alternatives and verify SL0 loss."""
from checkpoint6_load_audit import *
from ceramic_models import render_cap
import re
def stability(top,pair,gain,rails,capload,method):
    deck,_,_=flat(top,'cf-y5p-r700-sl0-limit',gain,600,4,pair=pair)
    deck=deck.replace('Vpos vp 0 18',f'Vpos vp 0 {rails}').replace('Vneg vn 0 -18',f'Vneg vn 0 {-rails}')
    deck=deck.replace('method=trap','method='+method)
    deck=re.sub(r'^Vin .*$', 'Vin src 0 dc 0 ac 1 pulse(0 .1 10u 10n 10n 30u 70u)',deck,flags=re.M)
    if capload: deck+=f'Cload out 0 {capload}\n'
    path=EVID/'stability'/f'{top}_{pair}_{gain}_{rails}_{capload}_{method}'
    execute(path,deck+control('ac dec 80 20 100Meg\nwrdata ac.dat v(out)\ntran 5n 75u 0 5n\nwrdata wave.dat v(out)'),timeout=90)
    a=read(path,'ac.dat'); h=a[:,1]+1j*a[:,2]; rel=20*np.log10(abs(h)/np.interp(1000,a[:,0],abs(h)))
    w=read(path,'wave.dat');t,y=w.T
    assert t[-1]>74.999e-6
    start=np.median(y[t<9e-6]); end=np.median(y[(t>30e-6)&(t<39e-6)]); peak=np.max(y[(t>10e-6)&(t<39e-6)])
    ripple=np.ptp(y[(t>30e-6)&(t<39e-6)])
    return dict(kind='stability',top=top,pair=pair,gain=gain,rails=rails,capload=capload,method=method,peak_dB=max(rel),response_20k_dB=float(np.interp(20000,a[:,0],rel)),step_V=float(end-start),overshoot_pct=float(100*(peak-end)/(.1*gain)),tail_ripple_uV=float(ripple*1e6),settled=bool(ripple<1e-4 and abs(end-start-.1*gain)<.002))
def sl_fixture(cap,mat):
    path=EVID/'sl0'/f'{mat}_{cap}'
    deck='SL0 part loss test\nVin a 0 dc 0 ac 1\n'+'\n'.join(render_cap('Ctest','a','0',cap*1e-12,25,mat))+'\n.temp 25\n'
    execute(path,deck+control('ac dec 20 100 1000000\nwrdata y.dat i(Vin)'))
    a=read(path,'y.dat');y=-(a[:,1]+1j*a[:,2])
    return dict(kind='SL_fixture',cap_pF=cap,profile=mat,DF_1MHz=float(y[-1].real/y[-1].imag),DF_1kHz=float(np.interp(1e3,a[:,0],y.real/y.imag)),C_1MHz_pF=float(1e12*y[-1].imag/(2*np.pi*1e6)))
def run(job):
    fn,args=job
    try: return fn(*args)|{'status':'complete'}
    except Exception as e: return dict(kind=fn.__name__,args=str(args),status='failed',why=str(e))
if __name__=='__main__':
    jobs=[]
    for cap,mat in product([4,10,39,47],['SL','SL0-limit']):jobs.append((sl_fixture,(cap,mat)))
    for top,rail,cl,m in product(['10p','q9'],[15,18],[0,1e-9],['trap','gear']):
        jobs.append((stability,(top,'bc414c-itt-fit',1,rail,cl,m)))
    for top,load in product(['q9'],[600,1e9]):
        jobs.append((lambda t,l:case(t,'cf-c0g-limit',2,l,17,pair='bc414c-itt-fit',detail=True), (top,load)))
    for load,dt in product([600,1e9],[.25,.0625]):
        jobs.append((lambda l,d:case('q9','cf-y5p-r700-sl0-limit',2,l,17,pair='bc414c-itt-fit',dt=d),(load,dt)))
    rows=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for r in pool.map(run,jobs):
            print(json.dumps(r),flush=True);rows.append(r);(OUT/'followup-results.json').write_text(json.dumps(rows,indent=2)+'\n')
