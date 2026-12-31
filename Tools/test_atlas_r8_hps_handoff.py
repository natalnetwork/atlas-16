#!/usr/bin/env python3
"""Semantic corruption checks of the verified Qsys handoff inventory."""
import argparse
from pathlib import Path
from review_atlas_r8_hps_handoff import files,audit
p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);a=p.parse_args();rows=files(a.archive,a.kit);r=audit(rows);assert r['verified_qsys_input_count']==133
# Mutate copies only, never generated source on disk.
def edit(suffix,old,new):
 c=dict(rows);n=next(n for n in c if n.endswith(suffix));assert old in c[n];c[n]=c[n].replace(old,new,1);return c
q=next(b for n,b in rows.items() if n.endswith('atlas_file_admin_hps.qsys'))
# Find exact XML parameter spellings from inspected edition.
import re,xml.etree.ElementTree as ET
cases=[]
for label,param,replacement in [('pinmux','EMAC1_PinMuxing','Unused'),('hard clock','F2H_AXI_CLOCK_FREQ','100000000'),('loanio','LOANIO_Enable','Yes')]:
 root=ET.fromstring(q);h=next(x for x in root.iter('module') if x.attrib.get('name')=='hps_0');par=next(x for x in h.findall('parameter') if x.attrib['name']==param)
 par.set('value',replacement);c=dict(rows);n=next(n for n in c if n.endswith('atlas_file_admin_hps.qsys'));c[n]=ET.tostring(root);cases.append((label,c))
v=next(b for n,b in rows.items() if n.endswith('/atlas_file_admin_hps.v'));depth=re.search(rb'\.SYNC_DEPTH\s*\(2\)',v);assert depth
cases.extend([('extra false path',edit('hps_0_hps_io_border.sdc',b'set_false_path -from * -to [get_ports hps_io_hps_io_emac1_inst_TX_CLK]',b'set_false_path -from * -to *')),('changed vendor interface',edit('hps_0_fpga_interfaces.sdc',b'*fpga_interfaces|f2sdram~FF_',b'*atlas16_top|f2sdram~FF_')),('reset depth',edit('/atlas_file_admin_hps.v',depth[0],depth[0].replace(b'(2)',b'(1)')))])
for label,c in cases:
 try:audit(c)
 except ValueError:print('PASS reject '+label)
 else:raise AssertionError('accepted '+label)
print('PASS exact 133 Qsys handoff sources, six corruption checks')
