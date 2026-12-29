"""Check application acceptance without rewriting historical diagnostic data."""
from pathlib import Path
import json
from build_model import render,render_550a_reference
p=Path(__file__).resolve().parent/'checkpoint6'
n=json.loads((p/'native-stability.json').read_text())
tests=[x for x in n if x['top']=='q9' and x['pair']=='bc414c-itt-fit' and x['loadcap']==0]
assert len(tests)==4 and all(x['settled'] for x in tests)
l=json.loads((p/'load-results.json').read_text())
rows=[x for x in l if x.get('top')=='q9' and x.get('pair')=='bc414c-itt-fit' and x.get('load_ohm')==600 and x.get('passive')=='cf-y5p-r700-sl0-limit' and x.get('status')=='complete']
assert len(rows)==1 and abs(rows[0]['THDN_pct']/.0032-1)<.02
assert render_550a_reference()==render('q9','published','cf-y5p-r700-sl0-limit',25,input_pair='bc414c-itt-fit')
print('Accepted loaded 2520 baseline for EQ development; in-circuit EQ validation pending.')
