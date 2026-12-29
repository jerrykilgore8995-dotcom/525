"""Repeat stability WITHOUT instrumentation zero-volt sources, original tolerance."""
from checkpoint6_load_audit import *
from bench import header
import re
def case_native(top,rails,loadcap,method,pair):
    lib,_=render(top,'published','cf-y5p-r700-sl0-limit',25,input_pair=pair)
    c,_=header(top,'published','cf-y5p-r700-sl0-limit',25,rails,1,600,loadcap)
    old,_=render(top,'published','cf-y5p-r700-sl0-limit',25)
    c=c.replace(old,lib).replace('method=trap','method='+method)
    c=re.sub(r'^Vin .*$', 'Vin src 0 dc 0 ac 1 pulse(0 .1 10u 10n 10n 30u 70u)',c,flags=re.M)
    p=EVID/'native'/f'{top}_{rails}_{loadcap}_{method}_{pair}'
    try:
        execute(p,c+control('ac dec 80 20 100Meg\nwrdata ac.dat v(out)\ntran 5n 75u 0 5n\nwrdata wave.dat v(out)'),timeout=90)
        w=read(p,'wave.dat');t,y=w.T; assert t[-1]>74.999e-6
        start=np.median(y[t<9e-6]);end=np.median(y[(t>30e-6)&(t<39e-6)])
        ripple=np.ptp(y[(t>30e-6)&(t<39e-6)]);pk=np.max(y[(t>10e-6)&(t<39e-6)])
        row=dict(status='complete',overshoot_pct=float((pk-end)*100/.1),step_V=float(end-start),tail_ripple_uV=float(ripple*1e6),settled=bool(ripple<1e-4 and abs(end-start-.1)<.002))
    except Exception as e:
        row=dict(status='failed',why=str(e),settled=False)
    if (p/'ac.dat').exists():
        a=read(p,'ac.dat');h=a[:,1]+1j*a[:,2]; row['AC_peak_dB']=float(db(max(abs(h))/np.interp(1000,a[:,0],abs(h))))
    return dict(top=top,rails=rails,loadcap=loadcap,method=method,pair=pair,**row)
if __name__=='__main__':
    jobs=list(product(['10p','q9'],[15,18],[0,1e-9],['trap','gear'],[None,'bc414c-itt-fit']))
    rows=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for x in pool.map(lambda x:case_native(*x),jobs):
            print(json.dumps(x),flush=True);rows.append(x);(OUT/'native-stability.json').write_text(json.dumps(rows,indent=2)+'\n')
