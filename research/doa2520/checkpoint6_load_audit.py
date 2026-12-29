"""Actual device loading and harmonic attribution; no harmonic tuning."""
from pathlib import Path
from itertools import product
from concurrent.futures import ThreadPoolExecutor
import json, math
import numpy as np
from bench import execute, read, control, db
from build_model import render
HERE=Path(__file__).resolve().parent
OUT=HERE/'checkpoint6'
EVID=HERE/'load_evidence'
OUT.mkdir(exist_ok=True)
F=1000
def phasors(t, w, n=30):
    end=t[-1]; start=end-8/F
    ii=(t>start)&(t<end)
    ts=np.r_[start,t[ii],end]
    ys=np.vstack([np.array([np.interp(start,t,x) for x in w.T]),w[ii],w[-1]])
    weights=np.r_[np.diff(ts)[0]/2,(ts[2:]-ts[:-2])/2,np.diff(ts)[-1]/2]
    dc=weights@ys/(end-start)
    z=2*(np.exp(-2j*np.pi*F*np.outer(np.arange(1,n+1),ts))*weights)@(ys-dc)/(end-start)
    return z,dc
def flat(top,passive,gain,load,level,rf_base=1000,mode="noninv", pair=None):
    lib,_=render(top,'published',passive,25,input_pair=pair)
    defs,parts=lib.split('.subckt DOA2520 ip im out vp vn com trim\n')
    parts=parts.split('.ends DOA2520')[0].splitlines()
    lines=[]; devices={}
    for l in parts:
        tok=l.split(); name=tok[0]
        tok=[('0' if x=='com' else x) for x in tok]
        if name.startswith('Q'):
            c,b,e,card=tok[1:5]
            for idx,suffix in [(1,'c'),(2,'b')]:
                inner=name.lower()+'_'+suffix
                lines.append(f'Vmon_{name}_{suffix} {tok[idx]} {inner} 0')
                tok[idx]=inner
            devices[name]=dict(ports=[c,b],ref=e,model=card,kind='bjt')
        elif name in ('XD1','XD2','XD3'):
            a,k,card=tok[1:4]; inner=name.lower()+'_a'
            lines.append(f'Vmon_{name}_a {a} {inner} 0')
            tok[1]=inner
            devices[name]=dict(ports=[a],ref=k,model=card,kind='diode')
        lines.append(' '.join(tok))
    vpeak=.775*10**(level/20)*math.sqrt(2)
    if mode=='noninv':
        amp=vpeak/gain
        fb=f'Vfb out im 0' if gain==1 else f'Rf out im {rf_base*(gain-1)}\nRg im 0 {rf_base}'
        fin='Rsrc src ip 150'
    else:
        amp=vpeak/gain*(1+150/rf_base)
        fb=f'Rf out im {rf_base*gain}'
        fin=f'Rsrc src infeed 150\nRin infeed im {rf_base}\nRplus ip 0 {150+rf_base/(1+1/gain)}'
    deck=f"""2520 measured node/port loading
{defs}
.temp 25
.options reltol=1e-8 abstol=1e-14 vntol=1e-10 trtol=2 method=trap
Vpos vp 0 18
Vneg vn 0 -18
Vin src 0 dc 0 ac 1 sin(0 {amp:.16g} {F})
{fin}
{fb}
Rload out 0 {load}
"""+'\n'.join(lines)+'\n'
    return deck,defs,devices
def case(top,passive,gain,load,level,rf_base=1000,mode='noninv',pair=None,dt=.125,detail=False):
    label=f'{top}_{passive}_g{gain}_r{load}_lev{level}_rf{rf_base}_{mode}_{pair}_dt{dt}'
    folder=EVID/label
    deck,defs,devices=flat(top,passive,gain,load,level,rf_base,mode,pair)
    nodes=sorted({n for d in devices.values() for n in d['ports']+[d['ref']] if n!='0'}|{'out'})
    signals=['v('+n+')' for n in nodes]
    current=[]
    for name,d in devices.items():
        for s in (['c','b'] if d['kind']=='bjt' else ['a']):
            current.append(f'i(Vmon_{name}_{s})')
    if detail: signals+=current
    step=dt*1e-6
    commands='op\nwrdata op.dat '+' '.join(signals)+f'\ntran {step:.15g} .012 .003 {step:.15g}\nwrdata wave.dat '+' '.join(signals)+'\nnoise v(out) Vin dec 80 20 30000\nsetplot noise1\nwrdata noise.dat onoise_spectrum'
    if not detail:
        commands='op\nwrdata op.dat v(out)\n'+f'tran {step:.15g} .012 .003 {step:.15g}\nwrdata wave.dat v(out)\nnoise v(out) Vin dec 80 20 30000\nsetplot noise1\nwrdata noise.dat onoise_spectrum'
    execute(folder,deck+control(commands),timeout=120)
    w=read(folder,'wave.dat'); op=read(folder,'op.dat')[0,1:]
    assert w[-1,0]>.01199999 and np.all(np.diff(w[:,0])>0)
    z,dc=phasors(w[:,0],w[:,1:])
    out=z[:,nodes.index('out') if detail else 0]
    n=read(folder,'noise.dat'); rms=abs(out[0])/np.sqrt(2)
    noise=np.sqrt(np.trapezoid(n[:,1]**2,n[:,0]))
    thd=np.linalg.norm(out[1:])/abs(out[0])
    row=dict(top=top,passive=passive,gain=gain,load_ohm=load,level_dBu=level,feedback_base_ohm=rf_base,mode=mode,pair=pair,step_us=dt,actual_dBu=db(rms/.775),THD_pct=100*thd,noise_uVrms=noise*1e6,THDN_pct=100*np.hypot(thd,noise/rms),K2_dBc=db(out[1]/out[0]),K3_dBc=db(out[2]/out[0]),K4_dBc=db(out[3]/out[0]),K5_dBc=db(out[4]/out[0]))
    if detail:
        attribution(folder,deck,defs,devices,nodes,op,w,z,out)
    return row
def attribution(folder,deck,defs,devices,nodes,op,w,z,out):
    node_idx={n:i for i,n in enumerate(nodes)}
    def voltage(n,values):
        return 0 if n=='0' else values[...,node_idx[n]]
    def complex_read(path,filename):
        g=read(path,filename);return g[:,1::2]+1j*g[:,2::2]
    nh=6; allcontrib={}; device_rows=[]
    i0=len(nodes)
    for name,d in devices.items():
        m=len(d['ports']); ref=d['ref']
        vals=np.array([voltage(p,op)-voltage(ref,op) for p in d['ports']])
        v=np.stack([voltage(p,z)-voltage(ref,z) for p in d['ports']],axis=-1)[:nh]
        i=z[:nh,i0:i0+m]; currents=op[i0:i0+m]; i0+=m
        Y=np.zeros((nh,m,m),complex); H=np.zeros((nh,m),complex)
        for col in range(m):
            path=folder/'linear'/name/str(col)
            isolated='Isolated actual operating point\n'+defs+'\n.temp 25\n.options reltol=1e-9 abstol=1e-14\n'
            isolated+='\n'.join(f'Vb{j} port{j} 0 DC {val:.16g} AC {int(j==col)}' for j,val in enumerate(vals))+'\n'
            isolated+=(f'Qtest port0 port1 0 {d["model"]}' if m==2 else f'Xtest port0 0 {d["model"]}')+'\n'
            ac=f'ac lin {nh} 1000 {nh*1000}\nwrdata y.dat '+' '.join(f'i(Vb{j})' for j in range(m))
            execute(path,isolated+control(ac))
            Y[:,:,col]=-complex_read(path,'y.dat')
            p=d['ports'][col]
            transfer=deck.replace('ac 1 sin','ac 0 sin')+f'Iprobe {p} {ref} DC 0 AC 1\n'
            execute(path/'transfer',transfer+control(f'ac lin {nh} 1000 {nh*1000}\nwrdata h.dat v(out)'))
            H[:,col]=complex_read(path/'transfer','h.dat')[:,0]
        residual=i-np.einsum('hij,hj->hi',Y,v)
        contribution=np.sum(H*residual,axis=1)
        allcontrib[name]=contribution
        def pair(x): return [float(x.real),float(x.imag)]
        wavev=[(w[:,1+node_idx[p]] if p!='0' else 0)-(w[:,1+node_idx[ref]] if ref!='0' else 0) for p in d['ports']]
        wavei=w[:,1+i0-m:1+i0]
        # Terminal power and emitter current are derived from actual instantaneous
        # port voltages and currents, including junction charging currents.
        # Mean power over an integer cycle drives steady thermal loading;
        # instantaneous electrical power includes reversible stored energy.
        t=w[:,0]; mask=t>=t[-1]-8/F
        power=np.sum(np.stack(wavev,axis=1)*wavei,axis=1)
        avg_power=float(np.trapezoid(power[mask],t[mask])/(t[mask][-1]-t[mask][0]))
        device_rows.append(dict(mean_terminal_power_W=avg_power,emitter_or_cathode_current_range_A=[float(np.min(-wavei.sum(axis=1))),float(np.max(-wavei.sum(axis=1)))],small_signal_port_Y_S=[[[pair(x) for x in y] for y in matrix] for matrix in Y],device=name,kind=d['kind'],dc_voltages=vals.tolist(),dc_currents_A=currents.tolist(),port_voltage_range_V=[[float(np.min(x)),float(np.max(x))] for x in wavev],port_current_range_A=[[float(np.min(x)),float(np.max(x))] for x in wavei.T],injected_H_V_per_A=[[pair(x) for x in y] for y in H],nonlinear_port_residual_A=[[pair(x) for x in y] for y in residual],contribution_Vpeak=[pair(x) for x in contribution],K2_contribution_dBc=db(contribution[1]/out[0]),K3_contribution_dBc=db(contribution[2]/out[0])))
    total=np.sum(list(allcontrib.values()),axis=0)
    summary=dict(devices=device_rows,actual_harmonic_Vpeak=[pair(x) for x in out[:nh]],reconstructed_harmonic_Vpeak=[pair(x) for x in total],K2_closure_error_pct=100*abs(total[1]-out[1])/abs(out[1]),K3_closure_error_pct=100*abs(total[2]-out[2])/abs(out[2]))
    (folder/'attribution.json').write_text(json.dumps(summary,indent=2)+'\n')
    (OUT/(folder.name+'-attribution.json')).write_text(json.dumps(summary,indent=2)+'\n')
def main():
    jobs=[]
    # Real test fixture sensitivity: different closed-loop gains/feedback loads, not fitted to hardware.
    for mode,gain,load in product(['noninv','inv'],[1,2,5,10],[600,1e9]):
        jobs.append(dict(top='10p',passive='cf-y5p-r700-sl0-limit',gain=gain,load=load,level=17,mode=mode))
    for rf_base,load in product([330,3300,10000],[600,1e9]):
        jobs.append(dict(top='10p',passive='cf-y5p-r700-sl0-limit',gain=2,load=load,level=17,rf_base=rf_base))
    for load in [75,150,300,600,1000,10000,1e9]:
        jobs.append(dict(top='10p',passive='cf-c0g-limit',gain=2,load=load,level=17,detail=load in [600,1e9]))
    for passive,load in product(['cf-y5p-r700-sl','cf-y5p-r1400-sl0-limit'],[600,1e9]):
        jobs.append(dict(top='10p',passive=passive,gain=2,load=load,level=17))
    for top,pair,load in product(['q9','10p'],[None,'bc414c-itt-fit'],[600,1e9]):
        jobs.append(dict(top=top,passive='cf-y5p-r700-sl0-limit',gain=2,load=load,level=17,pair=pair))
    def run(j):
        try: return case(**j)|{'status':'complete'}
        except Exception as e: return j|{'status':'failed','why':repr(e)}
    rows=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for r in pool.map(run,jobs):
            print(json.dumps(r),flush=True);rows.append(r);(OUT/'load-results.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__': main()
