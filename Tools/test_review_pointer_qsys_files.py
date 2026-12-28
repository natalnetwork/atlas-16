#!/usr/bin/env python3
"""Synthetic Qsys generated file fixture, explicit rejection of stale sources."""
import tempfile,shutil,xml.etree.ElementTree as ET
from pathlib import Path
from test_verify_hps_ddr_generated import fixture
from prepare_hps_ddr import derive
from review_pointer_qsys_files import review_files
with tempfile.TemporaryDirectory() as temp:
    r=Path(temp)/'qsys';derive(r,True)
    gen=r/'atlas_ddr_hps'/'synthesis';sub=gen/'submodules';sub.mkdir(parents=True)
    m=r/'atlas_ddr_hps.sopcinfo';v=gen/'atlas_ddr_hps.v'
    fixture(m,v,None);root=ET.parse(m)
    root.getroot().find("module[@name='extended_mailbox']").set('kind','atlas_hps_avalon_agent_pointer');root.write(m,encoding='utf-8')
    v.write_text(v.read_text().replace('endmodule','atlas_hps_avalon_agent_pointer extended_mailbox(); endmodule'))
    refs=[]
    for f in r.glob('ip/**/*.sv'):
        shutil.copyfile(f,sub/f.name);refs.append('set_global_assignment -name SYSTEMVERILOG_FILE [file join $::quartus(qip_path) "submodules/'+f.name+'"]')
    qip=gen/'atlas_ddr_hps.qip';qip.write_text('\n'.join(refs))
    result=review_files(r);assert result['mailbox_abi']=='1.1' and not result['physical_access_allowed'] and len(result['custom_source_sha256'])==4
    variants=[(sub/'atlas_hps_avalon_agent_pointer.sv',b'wrong'),(qip,b'empty')]
    for f,b in variants:
        old=f.read_bytes();f.write_bytes(b)
        try:review_files(r)
        except ValueError:pass
        else:raise AssertionError('stale source accepted')
        f.write_bytes(old)
    print('PASS generated native pointer Qsys file review synthetic fixture: exact source and QIP, stale file rejected')
