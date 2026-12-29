"""Opt-in passive characterization fixtures; checkpoint4 data only.
Analytic RC calibration was executed separately; ngspice checks not yet run.
No reference-renderer change. Supply measured/sensitivity coefficients explicitly.
"""
import json,math
import numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent
D=json.loads((HERE/'checkpoint4/analytical-results.json').read_text())
LOSS=D['c0g_loss']
def c0g_parts(name,a,b,C,*,a2_per_V2=None,a1_per_V=None,max_abs_V=50.,Rleak=1e11):
    """Passive RC ladder scaled to parallel measured C at 1MHz.
    Optional C(V)=C*(1+a1*V+a2*V^2) charge law, never inferred from THD.
    a1/a2 must both be provided and separately validated; None is uncharacterized.
    Rleak=100GΩ is a proxy lower-limit corner, NOT measured nominal.
    """
    if C<=0 or Rleak<=0 or max_abs_V<=0:raise ValueError('invalid passive parameters')
    scale=C/LOSS['points'][-1]['cap_rel']
    rs=LOSS['series_loss_at_1MHz']/(2*math.pi*1e6*scale)
    n=name.lower()+'_dielectric'
    lines=[f'R{name}_electrode {a} {n} {rs:.14g}',f'R{name}_ir {n} {b} {Rleak:.14g}']
    if a1_per_V is None and a2_per_V2 is None:
        lines.append(f'{name}_main {n} {b} {scale:.14g}')
    else:
        if a1_per_V is None or a2_per_V2 is None:raise ValueError('must supply both coefficients')
        points=[-max_abs_V,max_abs_V,0]
        if a2_per_V2!=0:
            x=-a1_per_V/(2*a2_per_V2)
            if abs(x)<max_abs_V:points.append(x)
        if min(1+a1_per_V*x+a2_per_V2*x*x for x in points)<=0:
            raise ValueError('nonpositive differential capacitance')
        v=f'v({n},{b})'
        # ngspice Q= charge expression: dq/dV=C(V). Explicit energy/charge
        # storage avoids the incorrect assumption Q=C(V)*V.
        lines.append(f"{name}_main {n} {b} Q='{scale:.14g}*({v}+{a1_per_V/2:.14g}*{v}^2+{a2_per_V2/3:.14g}*{v}^3)'")
    for i,(f,alpha) in enumerate(zip(LOSS['relaxation_frequency_Hz'],LOSS['relative_branch_caps'])):
        if alpha<=0: continue
        cc=alpha*scale;rr=1/(2*math.pi*f*cc);mid=f'{name.lower()}_relax{i}'
        lines.extend([f'R{name}_relax{i} {n} {mid} {rr:.14g}',f'C{name}_relax{i} {mid} {b} {cc:.14g}'])
    return '\n'.join(lines)
def cf_noise_psd(f, per_decade_uV_per_V):
    """One-sided fractional conductance noise PSD (1/Hz)."""
    f=np.asarray(f,dtype=float)
    if np.any(f<=0) or per_decade_uV_per_V<0:raise ValueError('positive f, nonnegative NI')
    return (per_decade_uV_per_V*1e-6)**2/(np.log(10)*f)
def cf_fractional_noise(fs,seconds,ni,seed,lo=20.,hi=30000.):
    """Independent zero-mean random fractional conductance, calibrated in expectation.
    FFT synthesis is band-limited (not white); do not repeat the block in a DAW.
    Noise in each decade is NI*1e-6 RMS in expectation. Using independent
    streams across parts, inject i_excess=v(a,b)*x(t)/R; retains Johnson R noise.
    """
    n=int(round(fs*seconds))
    if not 0<lo<hi<fs/2 or n<2 or fs/n>lo/2:raise ValueError('invalid bandwidth or too little data')
    rng=np.random.default_rng(seed);f=np.fft.rfftfreq(n,1/fs);m=(f>=lo)&(f<=hi)
    spec=np.zeros(len(f),complex)
    sd=np.sqrt(n*fs/4*cf_noise_psd(f[m],ni))
    spec[m]=(rng.standard_normal(m.sum())+1j*rng.standard_normal(m.sum()))*sd
    x=np.fft.irfft(spec,n=n)
    if np.max(abs(x))>=.1:raise ValueError('unexpected noise amplitude')
    return x
def cf_voltage_coefficient(sigma_percent_V,rated_V,gamma=1.3):
    """Williams & Thomas (1959) Eq 2, sign retained. Dimension: V^-gamma.
    Use only for measured/sensitivity 20k/50k carbon-film examples. Not known
    production 2520 resistors. Extrapolation from 1W high-voltage test uncertain.
    """
    if rated_V<=0 or not 1.2<=gamma<=1.9:raise ValueError('invalid physical inputs')
    return .009*sigma_percent_V/((1-.1**gamma)*rated_V**(gamma-1))
if __name__=='__main__':
    # Generate fixture lines for a 47pF part with the analytic frequency fit.
    # Nonlinearity remains explicitly uncharacterized.
    print(c0g_parts('Ctest','a','0',47e-12))
