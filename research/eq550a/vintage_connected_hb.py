"""Connected 550A native transistor-network linearization + nonlinear core HB.
All electrical topology / source / load / transformer windings native SPICE.
The 2520s and discrete buffers are linearized for this core-isolation test,
not represented as their large-signal distortion. Includes DC core bias and K2.
"""
from vintage_validation import *
from full_circuit import render
from dataclasses import dataclass
from scipy.optimize import brentq
@dataclass(frozen=True)
class Port(type(vintage().magnetic)):
    inj:int=0
    dc_inj:float=0.
    def render(self):
        return self.linear_render()+f'Iprobe corep p2 dc {self.dc_inj} ac {self.inj}\n.ends EQ_AP2503\n'
def transfer(m,s,f):
    data=[];bias=[]
    for i in (0,1):
        m1=Port(m.L_H,m.K,m.Cp_F,inj=i,dc_inj=i*.0001)
        ss=replace(s,magnetic=m1)
        net=render(ss,vin_expression=f'dc 0 ac {1-i}')
        d=E/'vintage_connected_port'/f'{s.load}_{f}_{i}'
        execute(d,net+control(f'op\nwrdata op.dat v(xtf.bflux) v(drive) v(pin2)\nac lin {NH} {f} {f*NH}\nwrdata ac.dat v(xtf.bflux) v(pin2)'),timeout=30)
        a=read(d,'ac.dat'); data.append((a[:,1]+1j*a[:,2],a[:,3]+1j*a[:,4]));bias.append(float(read(d,'op.dat')[0,1]))
    return (*data[0],*data[1],bias[0],(bias[1]-bias[0])/.0001)
def solve(m,f,lev,H):
    bs,ys,bi,yi,B0,dBdi=H
    d=np.zeros(N//2+1,complex);d[1]=N/2*.775*math.sqrt(2)*10**(lev/20)
    bsrc=np.zeros_like(d);bsrc[1:NH+1]=d[1:NH+1]*bs;bsrc[0]=N*B0
    bspec=bsrc.copy()
    for i in range(200):
        # DC flux is unconstrained by Faraday voltage: solve the nonlinear
        # DC MMF balance exactly rather than slow positive-feedback iteration.
        acb=np.fft.irfft(bspec,n=N)-bspec[0].real/N
        def dc_res(x):
            cur=field(acb+x,f).mean()*m.path_m/m.turns
            return x-B0-dBdi*cur
        left=-1.95-min(acb);right=1.95-max(acb)
        if left>=right or dc_res(left)*dc_res(right)>0:return dict(status='outside_material_domain',peak_B=float(max(abs(acb))))
        dc=brentq(dc_res,left,right,xtol=1e-11)
        bspec[0]=N*dc
        b=acb+dc
        I=np.fft.rfft(field(b,f)*m.path_m/m.turns)
        target=bsrc.copy();target[1:NH+1]+=bi*I[1:NH+1];target[0]=N*dc
        err=np.max(abs(target-bspec))/(N/2*max(abs(b).max(),1e-12))
        if err<2e-8:break
        bspec+=.2*(target-bspec)
    else:return dict(status='not_converged',error=float(err))
    y=d.copy();y[1:NH+1]=d[1:NH+1]*ys+I[1:NH+1]*yi
    k=abs(y[2:21])/abs(y[1])
    return dict(status='complete',THD_pct=100*float(np.linalg.norm(k)),K2_dBc=db(k[0]),K3_dBc=db(k[1]),K5_dBc=db(k[3]),peak_B_T=float(max(abs(b))),Bdc_T=float(bspec[0].real/N),output_dBu=db(abs(y[1])*2/N/math.sqrt(2)/.775),error=float(err))
rows=[]
for load in (600,10000):
    s=vintage(load);m=s.magnetic
    for f in (20,50,100,1000):
        H=transfer(m,s,f)
        for lev in (0,4,12,18):
            r=solve(m,f,lev,H);r.update(f_Hz=f,input_dBu=lev,load_ohm=load)
            rows.append(r);print(r,flush=True)
        (E/'vintage_connected_dc_hb.json').write_text(json.dumps(rows,indent=2))
