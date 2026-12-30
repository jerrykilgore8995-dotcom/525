"""Regenerate the startup guess from native ngspice ascii .op raw file."""
from pathlib import Path
import sys
inp=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'full_evidence/rt_op_default/op.raw'
a,b=inp.read_text().split('Values:\n')
names=[l.split()[1] for l in a.split('Variables:\n')[1].splitlines() if l.strip()]
vals=[float(l.split()[-1]) for l in b.splitlines() if l.strip()]
assert len(names)==len(vals)
d=dict(zip(names,vals))
with open(Path(__file__).with_name('op_seed.hpp'),'w') as f:
 f.write('#pragma once\n// Native selected-circuit DC operating point, used only as Newton initial guess.\nnamespace circuit550 {\ninline constexpr struct {const char* name; double v;} opSeed[]={\n')
 for k,v in d.items():
  if k.startswith('v('):f.write('{"%s",%.17g},\n'%(k[2:-1],v))
 f.write('};\ninline constexpr double primarySeed=%.17g;\n}\n'%d['i(l.xtf.ll0)'])
