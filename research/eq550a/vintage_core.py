"""Original-winding AP2503 research candidate; passive fitted M6 core.
Positive inverse-stop memory with measured-material-derived saturation,
eddy and excess losses. No output distortion injection or EQ curve fit.
"""
from dataclasses import dataclass,replace
from pathlib import Path
import json,numpy as np
from magnetic_material import M6Candidate
from full_circuit import Settings
P=Path(__file__).parent; E=P/'full_evidence'
def parameters():
    return json.loads((E/'generalized_core_fit.json').read_text())
def small_slope(p):
    return p['reversible_slopes'][0]+sum(p['reversible_tanh_slopes_A_m_T'])+sum(p['stop_weights_A_m_T'])
def table(x,y):
    return ','.join(f'{a:.12g},{b:.12g}' for a,b in zip(x,y))
def interp_expr(x,knots,vals):
    s=f'{vals[-1]:.12g}'
    for i in reversed(range(len(knots)-1)):
        a,b=knots[i:i+2]; y,z=vals[i:i+2]
        s=f'ternary_fcn({x}<{b:.12g},({y:.12g}+({(z-y)/(b-a):.12g})*({x}-{a:.12g})),{s})'
    return s
@dataclass(frozen=True)
class VintageCore(M6Candidate):
    # Numeric regularization of rigid stop boundary for native transient solver;
    # not a measured core parameter. Exact return-point update in periodic bench.
    slip_s:float=2e-6
    def linear_render(self):
        ll=self.L_H*(1-self.K);scale=self.lm/(self.turns*self.area);nA=self.turns*self.area
        eddy=nA*nA*12*self.resistivity/(self.lamination_m**2*self.area*self.path_m)
        l=['.subckt EQ_AP2503 p1 p2 s1a s1b s2a s2b s3a s3b',
             f'Rw0 p1 w0 {self.Rprimary_Ohm} tc1=.00393',f'Ll0 w0 corep {ll:.12g}',
             'Vmag corep m 0',f'Lmag m p2 {self.lm:.12g}',f'Hflux bflux 0 Vmag {scale:.12g}']
        for i in range(1,4):
            l += [f'Rw{i} s{i}a w{i} {self.Rsecondary_Ohm} tc1=.00393', f'Ll{i} w{i} e{i} {ll:.12g}',f'Ew{i} e{i} s{i}b corep p2 1',f'Fw{i} corep p2 Ew{i} -1']
            if self.Cp_F:l += [f'Cpa{i} w0 w{i} {self.Cp_F/6:.12g}',f'Cpb{i} p2 s{i}b {self.Cp_F/6:.12g}']
        l.append(f'Reddy corep p2 {eddy:.12g}')
        return '\n'.join(l)+'\n'
    def render(self):
        p=parameters(); s=small_slope(p)
        # Effective seam reluctance is optional; positive only. No intentional gap.
        if self.lm>self.turns**2*self.area/(self.path_m*s)*1.00001:
            raise ValueError('L exceeds ungapped measured-material estimate')
        l=[self.linear_render()]
        rev=[];k=p['reversible_knots_T'];sl=p['reversible_slopes']
        for i,a in enumerate(sl):
            if a<1e-9:continue
            term=f'max(0,abs(v(bflux))-{k[i]:.12g})'
            if i<len(sl)-1:term=f'min({k[i+1]-k[i]:.12g},{term})'
            rev.append(f'{a:.12g}*{term}')
        for a,b in zip(p['reversible_tanh_slopes_A_m_T'],p['reversible_tanh_scale_T']):
            if a>1e-9:rev.append(f'{a*b:.12g}*tanh(abs(v(bflux))/{b:.12g})')
        stops=[]
        for i,(r,w) in enumerate(zip(p['stop_radii_T'],p['stop_weights_A_m_T'])):
            if w<1e-9:continue
            z=f'zstop{i}';v=f'(v(bflux)-v({z}))'
            l += [f'Cstop{i} {z} 0 1 ic=0',f'Rstop{i} {z} 0 1e12',f'Bstop{i} 0 {z} I={{(max({v}-{r:.12g},0)-max(-{v}-{r:.12g},0))/{self.slip_s:.12g}}}']
            stops.append(f'{w:.12g}*{v}')
        rel=[]
        for i,(t,w) in enumerate(zip(p['relaxation_tau_s'],p['relaxation_weights_A_m_T'])):
            if w<1e-9:continue
            z=f'zrel{i}'; l += [f'Crel{i} {z} 0 1 ic=0', f'Brel{i} 0 {z} I={{(v(bflux)-v({z}))/{t:.12g}}}']
            rel.append(f'{w:.12g}*(v(bflux)-v({z}))')
        g=interp_expr('abs(v(bflux))',p['field_knots_T'],p['field_multiplier'])
        q=interp_expr('abs(v(bflux))',p['viscosity_knots_T'],p['viscosity_A_s_m_T'])
        expr=f"sgn(v(bflux))*({' + '.join(rev) or '0'})+({g})*({' + '.join(stops) or '0'})+({' + '.join(rel) or '0'})+({q})*v(corep,p2)/{self.turns*self.area:.12g}-{s:.12g}*v(bflux)"
        l += [f'Bmaterial corep p2 I={{{self.path_m/self.turns:.12g}*({expr})}}','.ends EQ_AP2503']
        return '\n'.join(l)+'\n'
def vintage(load=600,L=None,**opts):
    p=parameters();m=VintageCore(.25,.9999,8.1e-9)
    lm=m.turns**2*m.area/(m.path_m*small_slope(p))
    # Retain existing explicitly unmeasured leakage bracket. Derive open circuit
    # inductance from fitted permeability and geometry; no EQ correction.
    ll=.25*(1-.9999);L=lm+ll if L is None else L
    m=VintageCore(L,1-ll/L,8.1e-9,**opts)
    return replace(Settings(),load=load,magnetic=m,C41_F=470e-6,C41_profile='vishay-021-470')

@dataclass(frozen=True)
class VintageLinearization(VintageCore):
    def render(self):
        p=parameters();a=[self.linear_render()]
        # Exact linearization at B=0, relaxed state, zero DC bias.
        for i,(tau,w) in enumerate(zip(p['relaxation_tau_s'],p['relaxation_weights_A_m_T'])):
            if w<1e-8:continue
            R=self.turns**2*self.area/(self.path_m*w*tau)
            a += [f'Rvis{i} corep rl{i} {R:.12g}',f'Lvis{i} rl{i} p2 {R*tau:.12g}']
        q=p['viscosity_A_s_m_T'][0]
        if q>1e-8:a += [f'Rvisc corep p2 {self.turns**2*self.area/(self.path_m*q):.12g}']
        return '\n'.join(a+['.ends EQ_AP2503'])+'\n'

def vintage_linearized(load=600,L=None):
    """Small-signal exact linearization for electrical AC/phase only."""
    s=vintage(load,L);m=s.magnetic
    return replace(s,magnetic=VintageLinearization(m.L_H,m.K,m.Cp_F))
