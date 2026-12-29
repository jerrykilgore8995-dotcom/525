"""Regenerate quantitative checkpoint, explicitly separate reference types."""
import json,numpy as np
from pathlib import Path
P=Path(__file__).parent/'full_evidence'
def load(name):return json.loads((P/name).read_text())
r=load('selected_2503_matrix/all_settings.json');a=[x for x in r if not x['shelf']]
ferr=[abs(x['extremum_Hz']/x['nominal_Hz']-1)*100 for x in a]
gerr=[abs(x['extremum_dB']/x['gain_target_dB']-1)*100 for x in a]
c=np.load(P/'selected_2503_matrix/all_curves.npz')
chart=load('api_chart_comparison.json');errors=[]
for i,ch in enumerate(chart['lf_shelf_boost']):
    t=c[f'lo_shelf_{i}_12']
    errors.extend([np.interp(np.log(p['f_Hz']),np.log(t[:,0]),t[:,1])-p['chart_dB'] for p in ch['trace']])
errors=np.array(errors)
core=load('ap2503_state_validation.json');rate=load('ap2503_audio_rate.json')
w=load('ap2503_windings_validation.json');settled=load('ap2503_windings_settled.json')
tw=settled+[x for x in w if 100<x['frequency_Hz']<=1100]
s=dict(selected_matrix=dict(cases=len(r),bell_pass_count=sum(v<=5 for v in ferr),bell_count=len(a),bell_nominal_center_pass_pct=100*sum(v<=5 for v in ferr)/len(a),mean_center_error_pct=float(np.mean(ferr)),worst_center_error_pct=max(ferr),max_gain_detent_error_pct=max(gerr),outliers=[x for x,e in zip(a,ferr) if e>5]),
    manufacturer_LF_plot=dict(points=len(errors),RMS_dB=float(np.sqrt(np.mean(errors**2))),max_abs_dB=float(max(abs(errors))),RMS_pct_of_published_plateau=100*float(np.sqrt(np.mean(errors**2)))/chart['plateau_reference_dB'][0],worst_pct_of_published_plateau=100*float(max(abs(errors)))/chart['plateau_reference_dB'][0]),
    bandpass_candidate=next(x for x in load('circuit_tolerance_screen.json') if x['profile']=='physical_candidate')['filter_Hz'],
    core_causal=dict(cases=len(core),max_relative_field_RMS_error_pct=max(x['relative_field_RMS_error_pct'] for x in core),max_nonlinear_harmonic_vector_error_pct=max(x['nonlinear_harmonics_relative_vector_error_pct'] for x in core),rates=[dict(oversampling=o,max_complex_fundamental_error_pct=max(x['complex_fundamental_error_pct'] for x in rate if x['oversampling']==o)) for o in (4,8,16)]),
    winding_stream=dict(cases=len(w),settled_low_frequency_cases=len(settled),max_gain_error_pct=max(x['magnitude_error_pct'] for x in w),max_relative_THD_error_pct_50_1000=max(100*abs(x['THD_20k_pct']/x['periodic_reference_K2_K20_THD_pct']-1) for x in tw),max_newton_iterations=max(x['max_Newton_iterations'] for x in w),min_4x_single_stream_samples_per_s=min(x['samples_per_second'] for x in w if x['oversampling']==4)),
    native_tones=dict(total=len(load('accepted_dynamic_tones.json')),complete=sum(r['status']=='complete' for r in load('accepted_dynamic_tones.json'))),
    coupled_native_periodic=[dict(target_output_dBu=x['target_output_dBu'],status=x['status'],**{k:x['iterations'][-1][k] for k in ('THD_pct','output_dBu','current_relative_residual','harmonics_dBc')}) for x in load('coupled_periodic_test.json')])
(P/'realtime_checkpoint_summary.json').write_text(json.dumps(s,indent=2)+'\n')
print(json.dumps({k:v for k,v in s.items() if k!='selected_matrix'},indent=2))
