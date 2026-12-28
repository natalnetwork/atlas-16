#!/usr/bin/env python3
"""Fail-closed review of actual generated extended HPS metadata and ports.

This verifies a generated address map, not board IO/timing/physical
access. Synthetic fixtures validate rejection behavior; no metadata
is generated or live hardware opened by this script.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
SPEC=ROOT/"Spec/hps_extended_aperture.json"
MODULE="atlas_extended_hps"
PORTS={
    "clk_clk":("input",1),"reset_reset_n":("input",1),
    "mailbox_ctrl_mailbox_addr":("output",5),
    "mailbox_ctrl_mailbox_wdata":("output",32),
    "mailbox_ctrl_mailbox_read":("output",1),
    "mailbox_ctrl_mailbox_write":("output",1),
    "mailbox_ctrl_mailbox_rdata":("input",32),
    "mailbox_ctrl_protocol_fault":("output",1),
}

def require(condition,message):
    if not condition:raise ValueError(message)

def verify(metadata:Path,verilog:Path,module_name=MODULE,native_pointer=False):
    spec=json.loads(SPEC.read_text())
    root=ET.parse(metadata).getroot()
    require(root.get("name")==module_name,"wrong generated system name")
    agent=root.findall(".//module[@name='extended_mailbox']")
    kind=spec["component"]+("_pointer" if native_pointer else "")
    require(len(agent)==1 and agent[0].get("kind")==kind,"extended agent missing or wrong ABI profile")
    require(not root.findall(".//module[@name='rom_loader']"),"Stage A endpoint still present")
    endpoint=spec["instance"]+".slave"
    relative=int(spec["bridge_offset"],0)
    physical=int(spec["candidate_physical_base"],0)
    span=spec["span_bytes"]
    # Review maps as distinct address spaces. The LW bridge container
    # intentionally covers its children; all sibling devices must not.
    expected=[
        ("hps_0","h2f_lw_axi_master",relative),
        ("hps_0_bridges","h2f_lw",relative),
        ("mm_bridge_0","m0",relative),
        ("hps_0_arm_a9_0","altera_axi_master",physical),
        ("hps_0_arm_a9_1","altera_axi_master",physical),
    ]
    for mod,iface,wanted in expected:
        maps=root.findall(f".//module[@name='{mod}']/interface[@name='{iface}']")
        require(len(maps)==1,f"missing or ambiguous {mod}.{iface} map")
        blocks=maps[0].findall("memoryBlock")
        entry=[b for b in blocks if b.findtext("name")==endpoint]
        require(len(entry)==1,f"missing/ambiguous endpoint in {mod}.{iface}")
        try:
            actual=int(entry[0].findtext("baseAddress"),0)
            size=int(entry[0].findtext("span"),0)
        except (ValueError,TypeError) as e:
            raise ValueError(f"invalid endpoint metadata {mod}.{iface}") from e
        require(actual==wanted and size==span,f"wrong address/span in {mod}.{iface}")
        containers={"mm_bridge_0.s0","hps_0_bridges.axi_h2f_lw"}
        for b in blocks:
            name=b.findtext("name")
            if name in containers:
                # The actual expected container covers the endpoint.
                start=int(b.findtext("baseAddress"),0)
                length=int(b.findtext("span"),0)
                require(start<=wanted and start+length>=wanted+span,f"broken container {name}")
                continue
            if name==endpoint:continue
            require(name!="rom_loader.slave","Stage A endpoint still decoded")
            try:
                start=int(b.findtext("baseAddress"),0)
                length=int(b.findtext("span"),0)
            except (ValueError,TypeError) as e:
                raise ValueError(f"invalid sibling metadata {name}") from e
            require(length>0 and (start+length<=wanted or start>=wanted+span),
                    f"endpoint address collision with {name}")
    source=verilog.read_text()
    clean=re.sub(r"/\*.*?\*/|//[^\n]*","",source,flags=re.S)
    require(re.search(rf"\bmodule\s+{re.escape(module_name)}\s*\(",clean),"wrong generated Verilog module")
    if native_pointer:
        require(len(re.findall(r"\b"+re.escape(kind)+r"\s+extended_mailbox\s*\(",clean))==1,"native pointer wrapper not instantiated")
    # Qsys generated style: independent ANSI or body declarations.
    for name,(direction,width) in PORTS.items():
        pattern=rf"\b(input|output|inout)\s+(?:(?:wire|logic|reg)\s+)?(?:\[\s*(\d+)\s*:\s*(\d+)\s*\]\s*)?{name}\b"
        declarations=list(re.finditer(pattern,clean))
        require(len(declarations)==1,f"missing/ambiguous port {name}")
        g=declarations[0]
        size=abs(int(g[2])-int(g[3]))+1 if g[2] is not None else 1
        require(g[1]==direction and size==width,f"wrong direction/width on {name}")
    require(not re.search(r"\brom_ctrl_\w+",clean),"old generated ROM conduit present")
    return {
        "status":"metadata_review_only",
        "mailbox_abi": "1.1" if native_pointer else "1.0",
        "candidate_physical_base":spec["candidate_physical_base"],
        "span_bytes":span,
        "metadata_sha256":hashlib.sha256(metadata.read_bytes()).hexdigest(),
        "generated_hdl_sha256":hashlib.sha256(verilog.read_bytes()).hexdigest(),
        "physical_access_allowed":False,
    }

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sopcinfo",type=Path);p.add_argument("generated_verilog",type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.sopcinfo,a.generated_verilog),indent=2))
