#!/usr/bin/env python3
"""Check review-only full-board pin manifest against actual board manual."""
import csv,re,subprocess
from pathlib import Path
from test_hps_ddr_board import declarations
from audit_hps_ddr_fit import pinrows
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
m=HW/'hps_ddr_board/full_board_fpga_pin_manifest.csv'
rows=list(csv.DictReader(m.open()))
manual=subprocess.check_output(['pdftotext','-layout',str(ROOT/'Doc/DE10-Nano_User_manual.pdf'),'-'],text=True)
assert len(rows)==len({r['port'] for r in rows})==len({r['pin'] for r in rows})==52
for r in rows:
    assert r['io_standard']=='3.3-V LVTTL'
    assert re.search(r'^\s*'+re.escape(r['board_signal'])+r'\s+'+re.escape(r['pin'])+r'\s+.*3\.3',manual,re.M),r
ports=declarations((HW/'hps_ddr_board/atlas_hps_ddr_board_top.sv').read_text(),'atlas_hps_ddr_board_top')
expected={}
for name,(direction,width) in ports.items():
    if name.startswith('HPS_'):continue
    for bit in range(width):expected[name if width==1 else f'{name}[{bit}]']=direction
assert {r['port']:r['direction'] for r in rows}==expected
hard={n:'PIN_'+p for n,p,_,_ in pinrows((HW/'stage_a/output_files/hack.pin').read_text()) if n.startswith('HPS_')}
assert len(hard)==120 and not set(hard.values())&{r['pin'] for r in rows}
assert len(set(hard.values()))==120
print('PASS 52 full-board FPGA pin and direction references, exact DE10 manual 3.3V, no overlap with 120 reference HPS pins')
