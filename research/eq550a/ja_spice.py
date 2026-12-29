"""Stateful JA magnetic candidate, from measured M6 loop fit.
No promotion to normal profile: fit is imperfect and not low-flux qualified.
Same four winding topology, leakage, DC resistance, capacitance, eddy loss,
and bidirectional secondary loading as M6Candidate. No DSP curve shaping.
"""
from dataclasses import dataclass
from pathlib import Path
import math,json
from magnetic_material import M6Candidate,MU0
P=Path(__file__).parent
@dataclass(frozen=True)
class JACandidate(M6Candidate):
    def render(self):
        p=json.loads((P/'full_evidence/ja_material_fit.json').read_text())['parameters']
        ms,a,k,c,alpha=[p[n] for n in ('Ms_A_m','a_A_m','k_A_m','c','alpha')]
        rev=c*ms/(3*a)
        slope=1/(MU0*(1+rev/(1-alpha*rev)))
        gap=MU0*(self.turns**2*self.area/self.lm-self.path_m*slope)
        if gap<0:raise ValueError('JA core cannot realize supplied winding L and geometry')
        # Render the complete bidirectionally coupled winding circuit,
        # replacing reversible material current with H(B) state law.
        from dataclasses import replace
        # use M6 base with nonlinear=False, but its parameters() enforces gap
        # from the prior DC virgin curve. Render same topology directly for
        # JA's different small-signal material permeability.
        ll=self.L_H*(1-self.K);scale=self.lm/(self.turns*self.area);nA=self.turns*self.area
        eddy=nA*nA*12*self.resistivity/(self.lamination_m**2*self.area*self.path_m)
        l=['.subckt EQ_AP2503 p1 p2 s1a s1b s2a s2b s3a s3b',
            f'Rw0 p1 w0 {self.Rprimary_Ohm} tc1=.00393',f'Ll0 w0 corep {ll:.12g}',
            'Vmag corep m 0',f'Lmag m p2 {self.lm:.12g}',f'Hflux bflux 0 Vmag {scale:.12g}']
        for i in range(1,4):
            l += [f'Rw{i} s{i}a w{i} {self.Rsecondary_Ohm} tc1=.00393',
                  f'Ll{i} w{i} e{i} {ll:.12g}',f'Ew{i} e{i} s{i}b corep p2 1',f'Fw{i} corep p2 Ew{i} -1']
            if self.Cp_F:l += [f'Cpa{i} w0 w{i} {self.Cp_F/6:.12g}',f'Cpb{i} p2 s{i}b {self.Cp_F/6:.12g}']
        l += [
            '.func JAL(x) ternary_fcn(abs(x)<.05,x*(.333333333333333-x*x/45+2*x*x*x*x/945),1/tanh(x)-1/x)',
            '.func JAD(x) ternary_fcn(abs(x)<.05,.333333333333333-x*x/15+2*x*x*x*x/189,1/(x*x)-1/(tanh(x)*tanh(x))+1)',
            f'.func JAM(b,h) (b/{MU0:.16g}-h)',
            f'.func JAX(b,h) ((h+{alpha:.16g}*JAM(b,h))/{a:.16g})',
            f'.func JADIF(b,h) ({ms:.16g}*JAL(JAX(b,h))-JAM(b,h))',
            f'.func JAR(b,h) ({c*ms/a:.16g}*JAD(JAX(b,h)))',
            f'.func JAI(b,h,d) ternary_fcn(JADIF(b,h)*d>0,{1-c:.16g}*abs(JADIF(b,h))/({(1-c)*k:.16g}-{alpha:.16g}*abs(JADIF(b,h))),0)',
            f'.func JADHDB(b,h,d) (1/({MU0:.16g}*(1+(JAI(b,h,d)+JAR(b,h))/(1-{alpha:.16g}*JAR(b,h)))))',
            # C integrates H (units A/m, numerical voltage); finite 1e12
            # reference fixes DC only, not audible magnetic memory.
            'CHstate hstate 0 1 ic=0', 'RHreference hstate 0 1e12',
            f'BHstate 0 hstate I={{JADHDB(v(bflux),v(hstate),sgn(v(corep,p2)))*v(corep,p2)/{nA:.16g}}}',
            f'Bmaterial corep p2 I={{{self.path_m/self.turns:.16g}*(v(hstate)-{slope:.16g}*v(bflux))}}',
        ]
        if self.eddy_loss:l.append(f'Reddy corep p2 {eddy:.12g}')
        if self.Rcore_Ohm is not None:l.append(f'Rcore corep p2 {self.Rcore_Ohm}')
        l+=['.ends EQ_AP2503']
        return '\n'.join(l)+'\n'
