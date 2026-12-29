"""Qualification gate: report completed screens but fail strict promotion."""
import argparse,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent/'checkpoint2'
def get(n):return json.loads((HERE/n).read_text())
def main():
 p=argparse.ArgumentParser();p.add_argument('--strict',action='store_true');a=p.parse_args()
 ext=get('extended-results.json');ind=get('independent-results.json');fit=get('curve-fit.json');dynamic=get('dynamic-results.json');st=get('stability-results.json')
 rated=[x for x in ext+ind if x.get('kind')=='rated_output'];step=[x for x in ext if x.get('kind')=='step']
 checks=[
 ('SPICE fixture completion',len(ext)==82 and len(ind)==30 and all(x['status']=='complete' for x in ext+ind)),
 ('42 rated-output diagnostic screens',len(rated)==42 and all(x['rating_met'] for x in rated)),
 ('DC curve withheld points improve',fit['fit_holdout_weighted_RMS']<fit['baseline_holdout_weighted_RMS']),
 ('new Ceb/TR diagnostic corners static limits',len(dynamic['selected_device_audit'])==3 and all(x['passed']==x['count'] for x in dynamic['selected_device_audit'])),
 ('all loaded step tests settled',len(step)==36 and all(x['settled'] for x in step)),
 ('numerically robust capacitive-load stability',all(x['tail_ripple_peak_to_peak_V']<.0002 for x in st)),
 ('input impedance hardware test definition / discrepancy resolved',False),
 ('authenticated circuit and input pair',False),
 ('actual device dynamic, semiconductor noise and lot correlation',False),
 ('actual passive nonlinear charge & electrothermal characterization',False),
 ('real hardware holdouts, fidelity and real-time 44.1k parity',False)]
 for name,v in checks: print(('PASS' if v else 'BLOCKED')+' | '+name)
 return int(a.strict and not all(v for _,v in checks))
if __name__=='__main__':sys.exit(main())
