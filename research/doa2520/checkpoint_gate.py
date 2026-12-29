"""Read checkpoint data; report numeric checks and unresolved physical gates.
Exit nonzero in strict mode until a hardware-qualified checkpoint exists.
"""
import argparse,csv,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--strict',action='store_true')
    a=p.parse_args()
    rows=list(csv.DictReader((HERE/'checkpoint/standalone-results.csv').open()))
    dev=json.loads((HERE/'checkpoint/device-results.json').read_text())
    checks=[]
    def add(name,ok,detail):
        checks.append(dict(check=name,status='pass' if ok else 'blocked',detail=detail))
    add('solver completion',len(rows)==104 and all(x['status']=='complete' for x in rows),str(len(rows))+' cases; completion is not hardware accuracy')
    c=next(x for x in dev if x['card']=='published' and x['name']=='A525_2N4036')
    add('2N4036 reverse C_EBO',c['Ceb_pF']<=90,f"{c['Ceb_pF']:.2f} pF at 0.5 V, SGS-Thomson maximum 90 pF")
    diode=sorted((x for x in dev if x['card']=='published' and x['name']=='MZ2361'),key=lambda x:x['temp_C'])
    add('MZ2361 Vf at 25 C',1.24<=diode[0]['Vf_10mA']<=1.38,f"{diode[0]['Vf_10mA']:.6f} V at 10 mA")
    add('MZ2361 temperature sign',all(b['Vf_10mA']<a['Vf_10mA'] for a,b in zip(diode,diode[1:])), 'negative coefficient, full curve not verified')
    tones=[x for x in rows if x['kind']=='tone' and x['cards']=='published' and x['passive']=='cf-c0g-limit' and x['freq_Hz']=='1000' and x['level_target_dBu']=='17' and x['load_Ohm']=='600']
    vals=[float(x['thd_K2_K20_pct']) for x in tones]
    add('1 kHz numerical convergence',len(vals)==3 and (max(vals)-min(vals))/max(vals)<.001,str(vals))
    for gate in ['authenticated vintage topology','SKA4693 matched pair and individual flicker parameters','actual passive dielectric / voltage coefficients and electrothermal coupling','hardware gain / load / THD / phase / IMD / noise / stability holdouts','real-time implementation parity and 44.1 kHz aliasing']:
        add(gate,False,'independent hardware evidence or implementation unavailable at this checkpoint')
    for x in checks: print(x['status'].upper(),x['check'],x['detail'],sep=' | ')
    if a.strict and any(x['status']=='blocked' for x in checks): return 1
    return 0
if __name__=='__main__':sys.exit(main())
