#!/usr/bin/env python3
"""Reject incorrect fitted hard peripheral pin/clock classifications."""
import argparse,copy,subprocess
from pathlib import Path
from review_atlas_r8_hps_pins import review,validate,ROOT
from review_atlas_afsm_cdc_details import details
from review_atlas_afsm_timing_fix import get_rows
from audit_hps_ddr_fit import pinrows
p=argparse.ArgumentParser()
for n in ('fit','kit','cdc'):p.add_argument(n,type=Path)
a=p.parse_args();d=details(a.fit,a.kit,a.cdc);r=get_rows(a.fit);pins={n:(b,d,io) for n,b,d,io in pinrows(r['atlas_afsm_map.pin'].decode())}
t=subprocess.run(['pdftotext','-layout',str(ROOT/'Doc/DE10-Nano_User_manual.pdf'),'-'],capture_output=True,check=True).stdout.decode()
assert review(a.fit,a.kit,a.cdc)['matched_hard_peripheral_pins']==41
cases=[('wrong pin',lambda d,p:p.update({'HPS_USB_CLKOUT':('A1','input','3.3-V LVTTL')})),('wrong voltage',lambda d,p:p.update({'HPS_USB_CLKOUT':('G4','input','1.8 V')})),('wrong direction',lambda d,p:p.update({'HPS_USB_CLKOUT':('G4','output','3.3-V LVTTL')})),('unreviewed clock',lambda d,p:d['tables']['clocks'].append({'target':'UNKNOWN'})),('hard boundary path',lambda d,p:d['paths']['input']['hps_unexpected_paths'].append(['HPS_USB_CLKOUT','user_logic','sys_clk'])),('missing path',lambda d,p:d['paths']['input']['counts'].pop('HPS_USB_CLKOUT'))]
for name,mutate in cases:
 dd,pp=copy.deepcopy(d),dict(pins);mutate(dd,pp)
 try:validate(dd,pp,t)
 except ValueError:print('PASS reject '+name)
 else:raise AssertionError('accepted '+name)
print('PASS all 41 fitted HPS hard peripheral pins match exact board manual; no blanket timing waiver')
