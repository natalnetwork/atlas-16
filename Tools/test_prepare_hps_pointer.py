#!/usr/bin/env python3
"""Source-only native-pointer Qsys variant; only endpoint kind differs."""
from pathlib import Path
import tempfile,subprocess,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);legacy=p/'legacy';pointer=p/'pointer';tool=ROOT/'Tools/prepare_hps_ddr.py'
    subprocess.run([sys.executable,str(tool),str(legacy)],check=True)
    subprocess.run([sys.executable,str(tool),str(pointer),'--native-pointer'],check=True)
    a=ET.parse(legacy/'atlas_ddr_hps.qsys').getroot();b=ET.parse(pointer/'atlas_ddr_hps.qsys').getroot()
    m=b.find('module[@name="extended_mailbox"]')
    assert m.get('kind')=='atlas_hps_avalon_agent_pointer'
    m.set('kind','atlas_hps_avalon_agent');assert ET.tostring(a)==ET.tostring(b)
    ip=pointer/'ip/atlas_hps_avalon_agent'
    assert not (ip/'atlas_hps_avalon_agent_hw.tcl').exists()
    t=(ip/'atlas_hps_avalon_agent_pointer_hw.tcl').read_text()
    assert 'set_module_property NAME atlas_hps_avalon_agent_pointer' in t
    assert 'set_fileset_property QUARTUS_SYNTH TOP_LEVEL atlas_hps_avalon_agent_pointer' in t
    assert 'set_interface_property slave addressUnits WORDS' in t
    for name in ('atlas_hps_avalon_agent.sv','atlas_hps_avalon_agent_pointer.sv'):
        assert (ip/name).read_bytes()==(ROOT/'Hardware/hps_extended'/name).read_bytes()
        assert name in t
    assert not any(x.suffix in ('.sof','.rbf') for x in pointer.rglob('*'))
    assert (legacy/'ip/atlas_hps_avalon_agent/atlas_hps_avalon_agent_hw.tcl').is_file()
    print('PASS native pointer Qsys source-only, identical protected topology, distinct endpoint kind, no programming files')
