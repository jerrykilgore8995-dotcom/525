"""Approximate chart readbacks, not raw data. Do not fit an audio transfer to them."""
import json
from pathlib import Path
E=Path(__file__).resolve().parent/'full_evidence'
hb=json.loads((E/'xf_harmonic_balance.json').read_text())
# CineMag CMOQ-2S datasheet p4: centers of visible 20/50Hz traces,
# read on printed logarithmic % axis. No test fixture is stated for this panel.
points=[(20,0,.055),(20,14,.029),(20,28,.40),
        (50,0,.040),(50,14,.013),(50,28,.013)]
comparisons=[]
for f,level,ref in points:
    for r in hb:
        if (r['candidate']=='cinemag_sample' and r['f_Hz']==f
            and r['input_dBu']==level and r['model'] in ('ja','ja_dynamic')):
            comparisons.append(dict(f_Hz=f,input_dBu=level,reference_THD_pct=ref,
                model=r['model'],assumed_source_ohm=r['source_ohm'],
                assumed_load_ohm=r['load_ohm'],simulated_THD_pct=r['THD_pct'],
                relative_error_pct=100*(r['THD_pct']/ref-1)))
# JLM image: original units black, gray and cyan; red is replacement.
# Read broad envelopes only, limited by line overlap and graph resolution.
# Level, winding connection, source impedance and load unspecified.
jlm=[(10,.73,.97),(20,.10,.12),(50,.035,.055),(100,.020,.030),(1000,.003,.010)]
out=dict(cinemag=dict(source='https://cinemag.biz/output/PDF/CMOQ-2.pdf',
    status='approximate hardware clone comparison; panel fixture unknown; not vintage acceptance',
    comparisons=comparisons),
    jlm=dict(source='https://www.jlmaudio.com/shop/images/source/JLM2503_800.jpg',
    status='vintage hardware THD sweep; stimulus and termination unspecified; no quantitative match score',
    approximate_original_envelopes=[dict(f_Hz=f,THD_pct_low=lo,THD_pct_high=hi) for f,lo,hi in jlm]))
(E/'hardware_transformer_comparison.json').write_text(json.dumps(out,indent=2)+'\n')
