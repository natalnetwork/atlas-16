#!/usr/bin/env python3
"""Create a separate ungenerated extended HPS source from verified Stage A.

No hardware or device-file access; does not modify Stage A or run
Platform Designer automatically. Explicit generated metadata/pin review
is required before an application may map the proposed aperture.
"""
from pathlib import Path
import argparse
import json
import re
import shutil
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"Hardware/stage_a"
COMP=ROOT/"Hardware/hps_extended"
SPEC=ROOT/"Spec/hps_extended_aperture.json"

def derive(destination: Path):
    spec=json.loads(SPEC.read_text())
    assert spec["status"]=="proposed_source_only_not_generated"
    assert not spec["physical_access_allowed"]
    assert spec["word_bytes"]==4 and spec["word_count"]==32
    offset=int(spec["bridge_offset"],0)
    span=spec["span_bytes"]
    assert offset%span==0 and span==spec["word_bytes"]*spec["word_count"]
    assert int(spec["candidate_physical_base"],0)==int(spec["lw_bridge_base"],0)+offset
    original=(BASE/"hack_hps_sys.qsys").read_text()
    metadata=ET.parse(BASE/"hack_hps_sys.sopcinfo").getroot()
    # Existing decoded spans from the actual checked-in Stage A generation.
    interconnect_span=None
    for block in metadata.findall(".//memoryBlock"):
        name=block.findtext("name")
        base=block.findtext("baseAddress")
        size=block.findtext("span")
        if not (name and base and size): continue
        base=int(base,0); size=int(size,0)
        if name=="mm_bridge_0.s0" and base==0: interconnect_span=size
        if name in ("rom_loader.slave","jtag_uart.avalon_jtag_slave","ILC.avalon_slave",
                    "sysid_qsys.control_slave","button_pio.s1","led_pio.s1","dipsw_pio.s1"):
            if base<0x40000: assert offset+span<=base or offset>=base+size, (name,base,size)
    assert interconnect_span is not None and offset+span<=interconnect_span

    before=ET.fromstring(original)
    assert len([m for m in before.findall("module") if m.get("kind")=="hps_rom_loader"])==1
    # Substitute only the endpoint itself and its named conduit. Retain the
    # clock/reset and all HPS/DDR/GHRD settings verbatim. Keep the old 0x8000
    # window unmapped in this separate project; Stage A stays unchanged.
    x=original.replace('kind="hps_rom_loader"','kind="atlas_hps_avalon_agent"')
    x=x.replace("rom_loader","extended_mailbox").replace("rom_ctrl","mailbox_ctrl")
    pattern=r'(<connection\s+kind="avalon"\s+version="25\.1"\s+start="mm_bridge_0\.m0"\s+end="extended_mailbox\.slave">.*?<parameter name="baseAddress" value=")0x8000(")'
    x,count=re.subn(pattern,lambda m:m.group(1)+f"0x{offset:04x}"+m.group(2),x,flags=re.S)
    assert count==1
    after=ET.fromstring(x)
    maps=[(c.get("start"),c.get("end"),next((p.get("value") for p in c.findall("parameter") if p.get("name")=="baseAddress"),None)) for c in after.findall("connection")]
    assert ("mm_bridge_0.m0","extended_mailbox.slave","0x9000") in maps
    assert ("clk_0.clk","extended_mailbox.clock_sink",None) in maps
    assert ("clk_0.clk_reset","extended_mailbox.reset_sink",None) in maps
    assert any(e.get("name")=="mailbox_ctrl" and e.get("internal")=="extended_mailbox.mailbox_ctrl" for e in after.findall("interface"))
    assert not any(m.get("name")=="rom_loader" for m in after.findall("module"))
    for name in ("hps_0","clk_0","mm_bridge_0"):
        a=next(m for m in before.findall("module") if m.get("name")==name)
        b=next(m for m in after.findall("module") if m.get("name")==name)
        assert ET.tostring(a)==ET.tostring(b), name
    # Refuse an existing output directory to avoid clobbering user data.
    destination.mkdir(parents=True,exist_ok=False)
    (destination/"atlas_extended_hps.qsys").write_text(x)
    ip=destination/"ip";ip.mkdir()
    for name in ("atlas_hps_avalon_agent.sv","atlas_hps_avalon_agent_hw.tcl"):
        shutil.copyfile(COMP/name,ip/name)
    shutil.copyfile(SPEC,destination/SPEC.name)
    print("PASS derived extended HPS source, 128-byte candidate 0xFF209000 (NOT generated)")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",type=Path)
    derive(p.parse_args().destination)
