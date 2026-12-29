"""Vishay Draloric manufacturer C(E) and DF(f) derived component models.

No target-amplifier harmonic fitting. Keep material alternatives separate.
Run python ceramic_models.py to regenerate passive loss fit and charge curves.
"""
from pathlib import Path
import json, math
import numpy as np
from scipy.optimize import nnls, least_squares

HERE=Path(__file__).resolve().parent
DATA=json.loads((HERE/'checkpoint5/ceramic-source-data.json').read_text())
FIT_PATH=HERE/'checkpoint5/ceramic-fit.json'
EPS0=8.8541878128e-12

def fit_loss(f,df):
    # A passive distribution of Debye relaxation modes; no independent DA
    # parameters are asserted. Positive resistors carry thermal noise.
    # Search a log-grid of possible time constants; the digitized loss curve
    # determines branch weights. Electrode loss is a series resistance.
    f=np.asarray(f); df=np.asarray(df); w=2*np.pi*f
    fc=np.logspace(1,8,29)
    x=f[:,None]/fc
    mat=np.c_[x/(1+x*x),f/1e6]
    approx=nnls(mat/df[:,None],np.ones(len(df)),maxiter=2000)[0]
    keep=approx[:-1]>1e-9
    fc=fc[keep]; z0=np.r_[approx[:-1][keep],approx[-1]]
    def adm(par,freq):
        s=2j*np.pi*np.asarray(freq)
        # C normalized to 1 F; Re/Im(Y) -> tan delta
        tau=1/(2*np.pi*fc)
        yy=s*(1+np.sum(par[:-1]/(1+s[:,None]*tau),axis=1))
        return 1/(1/yy+par[-1]/(2*np.pi*1e6))
    fit=least_squares(lambda p: (adm(p,f).real/adm(p,f).imag-df)/df,
                      z0,bounds=(0,np.inf),xtol=1e-12,ftol=1e-12,gtol=1e-12)
    par=fit.x
    return dict(relaxation_Hz=fc.tolist(),ratio_to_fast_C=par[:-1].tolist(),
                series_R_times_fast_C_s=float(par[-1]/(2*np.pi*1e6)),
                fitted_df=(adm(par,f).real/adm(par,f).imag).tolist(),
                max_relative_DF_error=float(max(abs((adm(par,f).real/adm(par,f).imag-df)/df))))

def build_fit():
    result={}
    for material in ('R700','R1400','SL'):
        fit=fit_loss(DATA['loss_freq_Hz'],DATA[material+'_DF' if material!='SL' else 'SL_Class1_proxy_DF'])
        if material!='SL':
            x=np.array(DATA['field_V_per_mm'])/1000
            y=np.array(DATA[material+'_delta_C_pct'])/100
            # Even field response avoids artificial asymmetry on sign reversal.
            # Plain least squares, no tuned nonlinear bounds/clip or match to 2520.
            M=np.c_[x*x,x**4,x**6] if material=="R700" else np.c_[x*x,x**4]
            a=np.linalg.lstsq(M,y,rcond=None)[0]
            fit['C_E_coefficients']=a.tolist()
            fit['C_E_fit_pct']=(100*M@a).tolist()
            fit['max_C_E_error_pct']=float(max(abs(100*(M@a-y))))
        result[material]=fit
    FIT_PATH.write_text(json.dumps(result,indent=2)+'\n')
    return result

def geometry_thickness_mm(material,cap,diameter_mm):
    # Parallel plate relationship using full published maximum outside
    # diameter as electrode area. A geometry-derived UPPER estimate of
    # thickness, not a measured layer thickness or known vintage part.
    area=math.pi*(diameter_mm*1e-3/2)**2
    return 1e3*EPS0*DATA['relative_permittivity'][material]*area/cap

def render_cap(name,a,b,cap,temp,material,nonlinear=True,diameter_mm=2.5,
               thickness_mm=None):
    """Render charge-conserving two-terminal capacitor plus physical losses.

    Family SL uses manufacturer class-1 zero voltage dependence. We explicitly
    do not synthesize unmeasured SL K2/K3. Loss curve is a Class1 family proxy.
    C(E) measured at 1 kHz and ~23C; temperature curves/age not inferred here.
    Rated nominal capacitance is kept at measuring frequency and 25C.
    """
    sl0_limit=material=="SL0-limit"
    if sl0_limit: material="SL"
    fit=json.loads(FIT_PATH.read_text())[material]
    fc=np.array(fit['relaxation_Hz'])
    ratios=np.array(fit['ratio_to_fast_C'])
    tau=1/(2*np.pi*fc)
    fref=1e6 if material=='SL' else 1000.
    rs0=fit['series_R_times_fast_C_s']
    if sl0_limit:
        # Vishay D-series SL0, doc 28549: DF max at 1 MHz, 0.001
        # for C>=30pF; below 30pF DF max fraction=1/(400+20*C_pF).
        # Keep the manufacturer class-1 curve shape as a proxy, scaled
        # to the actual part-family specification (not typical).
        from scipy.optimize import brentq
        limit=.001 if cap>=30e-12 else 1/(400+20*cap*1e12)
        ss=2j*np.pi*1e6
        def err(scale):
            yy=ss*(1+np.sum(scale*ratios/(1+ss*tau)))
            yn=1/(1/yy+scale*rs0)
            return yn.real/yn.imag-limit
        scale=brentq(err,0,100)
        ratios=ratios*scale
        rs0*=scale
    s=2j*np.pi*fref
    y0=s*(1+np.sum(ratios/(1+s*tau)))
    yn=1/(1/y0+rs0)
    # Match measured nominal parallel capacitance at reference frequency.
    cfast=cap/(yn.imag/(2*np.pi*fref))
    # AVX typical code SL temperature slope unspecified (+350 to -1500 ppm);
    # no chosen TC without known material. 25C nominal; other temps diagnostic.
    prefix=name.lower()
    inner=prefix+'_ceramic'
    out=[f"R{name}_electrode {a} {inner} {max(rs0/cfast,1e-6):.15g}",
         f"R{name}_insulation {inner} {b} {DATA['insulation_min_ohm']['SL' if material=='SL' else 'Y5P']:.15g}"]
    if nonlinear and material!='SL':
        d=thickness_mm if thickness_mm is not None else geometry_thickness_mm(material,cap,diameter_mm)
        if d<=0: raise ValueError('positive dielectric thickness required')
        vscale=1000*d
        coeff=fit["C_E_coefficients"]
        # C(E) differential capacitance from source; integrate dQ=C(V)dV.
        # Apply dielectric voltage dependence to the total low-frequency C
        # in the fast branch, not to the separate small-signal resistive loss.
        # Valid only on the published field interval. Validation rejects
        # out-of-range stress; polynomial is not claimed outside that range.
        v=f"v({inner},{b})"
        terms=[f"{cfast:.16g}*{v}"]
        for i,co in enumerate(coeff,1):
            n=2*i+1
            terms.append(f"({cap*co/(n*vscale**(n-1)):.16g})*"+"*".join([v]*n))
        q="("+"+".join(terms)+")"
        out.append(f"{name} {inner} {b} Q={{{q}}}")
    else:
        out.append(f"{name} {inner} {b} {cfast:.15g}")
    for i,(r,t) in enumerate(zip(ratios,tau)):
        if r<1e-10: continue
        c=cfast*r
        n=f"{prefix}_relax{i}"
        out.extend([f"R{name}_relax{i} {inner} {n} {t/c:.15g}",
                    f"C{name}_relax{i} {n} {b} {c:.15g}"])
    return out

if __name__=='__main__':
    print(json.dumps(build_fit(),indent=2))
