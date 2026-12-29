"""Render the complete vintage 2520 SPICE circuit, keeping uncertainty explicit."""
import math
import re
from pathlib import Path
HERE = Path(__file__).resolve().parent

# Published model parameters (not re-fitted to 2520 output).
# National-labelled model dated 1988-09-07; https://techlib.com/misc/spice.htm
CARDS = {
"A525_TIS98": "NPN(Is=4.872f Xti=3 Eg=1.11 Vaf=100 Bf=9.599k Ne=1.315 Ise=14.65f Ikf=.1434 Xtb=1.5 Br=6.935 Nc=2 Isc=0 Ikr=0 Rc=.7 Cjc=8.866p Mjc=.4312 Vjc=.75 Fc=.5 Cje=10.49p Mje=.4602 Vje=.75 Tr=565p Tf=405.1p Itf=.18 Vtf=3 Xtf=2.5 Rb=10)",
# Motorola-labelled model as mirrored by KiCad; metadata omitted.
"A525_2N3053": "NPN(IS=71.1f NF=1 BF=260 VAF=113 IKF=.42 ISE=27.3p NE=2 BR=4 NR=1 VAR=20 IKR=.63 RE=.0736 RB=.294 RC=.0294 XTB=1.5 CJE=79.2p VJE=1.1 MJE=.5 CJC=25.5p VJC=.3 MJC=.3 TF=858p TR=596n)",
# MCE 1997-05-27 fit referencing Motorola Q4/94 databook, not an API sample.
"A525_2N4036": "PNP(IS=102f NF=1 BF=104 VAF=145 IKF=.6 ISE=126p NE=2 BR=4 NR=1 VAR=28 IKR=.9 RE=.0515 RB=.206 RC=.0206 XTB=1.5 CJE=251p VJE=1.1 MJE=.5 CJC=80.9p VJC=.3 MJC=.3 TF=1.38n TR=961n)",
}

def val(s):
    match = re.fullmatch(r"([0-9.]+)([kmunpf]?)",s.lower())
    if not match: raise ValueError(s)
    a,b=match.groups()
    return float(a)*{"":1,"k":1e3,"m":1e-3,"u":1e-6,"n":1e-9,"p":1e-12,"f":1e-15}[b]

def resistor_range(r):
    # Stackpole CF/CFQ 2025 datasheet limits; no claim about actual vintage BOM.
    return 400e-6 if r<10 else -400e-6 if r<1e4 else -500e-6 if r<1e5 else -850e-6

def excess_noise(r, upper=False):
    # Volts RMS per volt DC per frequency decade, typical/limit from CF table.
    return (0.2 if upper else 0.15)*1e-6 if r<1e5 else (0.4 if upper else 0.32)*1e-6

def render(topology="10p", cards="published", passive="ideal", temp=27., inject=None, input_pair=None, junction_dtemp_C=None):
    """Return subcircuit (ports ip im out vp vn com trim) and resistor network metadata.
    'cf-c0g-limit' is an explicitly labelled sensitivity corner, not a vintage BOM.
    Coefficients without source measurements are NOT filled with made-up values.
    """
    ceramic = passive.startswith("cf-y5p-")
    ceramic_profiles = {
        "cf-y5p-r700-sl": ("R700", True),
        "cf-y5p-r1400-sl": ("R1400", True),
        "cf-y5p-r700-sl0-limit": ("R700", True),
        "cf-y5p-r1400-sl0-limit": ("R1400", True),
        "cf-y5p-r700-sl-linear": ("R700", False),
        "cf-y5p-r1400-sl-linear": ("R1400", False),
    }
    if ceramic and passive not in ceramic_profiles:
        raise ValueError("unknown ceramic profile "+passive)
    source=(HERE/"legacy/discrete-opamps.lib").read_text()
    models=(HERE/"legacy/device-models.lib").read_text()
    sub="DOA2520_DRAWN" if topology=="drawn" else "DOA2520_Q9_CORE"
    block=source.split(".subckt "+sub+" ")[1].split(".ends "+sub)[0].splitlines()[1:]
    if cards=="published":
        for name, definition in CARDS.items():
            models=re.sub(r"(?im)^\.model "+name+r" [^\n]*", ".model "+name+" "+definition,models)
    elif cards!="legacy": raise ValueError(cards)
    model_names = {"A525_2N5087", "A525_MATCH_N", "A525_TIS98", "A525_2N3053", "A525_2N4036", "A525_MZ2361"}
    models="\n".join(m.group(0) for m in re.finditer(r"(?im)^\.model ([^ ]+) [^\n]*(?:\n\+[^\n]*)*", models) if m.group(1) in model_names)
    if input_pair is not None:
        if input_pair != "bc414c-itt-fit" or cards != "published":
            raise ValueError("input_pair requires published cards and a known candidate")
        # Opt-in only: documented BC414C-derived diagnostic model. Existing
        # 9-transistor reference remains unchanged until topology is verified.
        candidate=(HERE/"checkpoint3/bc414c-candidate.lib").read_text().split(".model BC414C_ITT_FIT ",1)[1].strip()
        models=re.sub(r"(?im)^\.model A525_MATCH_N [^\n]*(?:\n\+[^\n]*)*",
                      ".model A525_MATCH_N "+candidate,models)
    if cards=="published":
        # The MZ2361 is a TWO-junction stabistor. A single ideality-factor-2
        # diode fits Vf at one temperature but produces the wrong temperature
        # characteristic in ngspice. Split the existing room-temperature fit
        # into physical series junctions. CJO/TT still lack measured validation.
        models+="\n.model MZ2361_J D(IS=1.15e-13 N=1 RS=.325 CJO=6p TT=6n EG=1.11 XTI=3)\n.subckt MZ2361_PAIR a k\nDja a midpoint MZ2361_J\nDjb midpoint k MZ2361_J\n.ends MZ2361_PAIR"
    # Optional temperature offsets from external electrothermal solve.
    # No thermal constants are silently assumed by the electrical model.
    offsets = dict(junction_dtemp_C or {})
    if any(not re.fullmatch(r"Q[1-9]", k) or not math.isfinite(v) for k,v in offsets.items()):
        raise ValueError("invalid junction temperature offsets")
    # Keep complete original circuit, exposing actual trim terminal.
    parts=[]; resistors={}
    for line in block:
        if not line.strip(): continue
        if line.startswith("C5 ") and topology!="drawn":
            line="C5 "+("im bias_lower 10p" if topology=="10p" else "q2c bias_lower 47p")
        if line.startswith("R4 ") or line.startswith("R5 "):
            line=line.replace("trim_tap","trim")
        name,a,b,*rest=line.split()
        if name.startswith("R"):
            r=val(rest[0])
            if passive=="cf-c0g-limit" or ceramic:
                tc=resistor_range(r)
                r*=1+tc*(temp-25)
                line=f"{name} {a} {b} {r:.12g}"
            resistors[name]=(a,b,r)
            if name==inject: parts.append(f"Itestloss {a} {b} dc 0 ac 1")
        elif name.startswith("D") and cards=="published":
            line=f"X{name} {a} {b} MZ2361_PAIR"
        elif name.startswith("C") and ceramic:
            from ceramic_models import render_cap
            material, nonlinear = ceramic_profiles[passive]
            # CAPI's published dielectric choices are a provenance lead only.
            # Preserve this circuit's existing C4/C5 values and connectivity.
            parts.extend(render_cap(name,a,b,val(rest[0]),temp,
                          material if name=="C1" else ("SL0-limit" if passive.endswith("sl0-limit") else "SL"),nonlinear))
            continue
        elif name.startswith("C") and passive=="cf-c0g-limit":
            # KEMET leaded C0G 0.15% maximum DF at 1 MHz for <=1000 pF.
            # Real series loss at the specified test frequency, extrapolation
            # is a sensitivity model only. IR >= min(1000 Mohm*uF/C,100 Gohm).
            cap=val(rest[0]); esr=.0015/(2*math.pi*1e6*cap)
            ir=min(1e9/(cap*1e6),1e11)
            # plus TC corner; cap remains a SPICE energy-storage element.
            cp=cap*(1+30e-6*(temp-25))
            midpoint=name.lower()+"_dielectric"
            parts.extend([f"R{name}_esr {a} {midpoint} {esr:.12g}",
                          f"{name} {midpoint} {b} {cp:.12g}",
                          f"R{name}_leak {midpoint} {b} {ir:.12g}"])
            continue
        if name.startswith("Q") and name in offsets:
            line+=f" dtemp={offsets[name]:.12g}"
        parts.append(line)
    return models+"\n.subckt DOA2520 ip im out vp vn com trim\n"+"\n".join(parts)+"\n.ends DOA2520\n",resistors

def render_550a_reference(temp=25., junction_dtemp_C=None):
    """User-accepted loaded 2520 reference for the next EQ circuit study.

    Keep the whole network and the 47pF C5 connection. This is the tested
    loaded operating-point baseline, not a universal hardware qualification.
    The enclosing EQ circuit must establish its own real loads and feedback.
    """
    return render("q9", "published", "cf-y5p-r700-sl0-limit", temp,
                  input_pair="bc414c-itt-fit", junction_dtemp_C=junction_dtemp_C)

if __name__=="__main__":
    print(render(passive="cf-c0g-limit")[0])
