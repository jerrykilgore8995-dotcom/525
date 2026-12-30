"""Rebuild exact 4x Kaiser-window polyphase prototype."""
from scipy.signal import firwin
from pathlib import Path
h=firwin(641,21025/88200,window=('kaiser',10.5))
with Path(__file__).with_name('aa_fir.hpp').open('w') as f:
 f.write('#pragma once\n// 641-tap linear phase Kaiser FIR at 4x; normalized to 44.1k base.\nnamespace circuit550 { inline constexpr double aaTaps[]={\n')
 for x in h:f.write('%.17g,\n'%x)
 f.write('}; }\n')
