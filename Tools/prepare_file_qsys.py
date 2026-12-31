#!/usr/bin/env python3
"""Source-only separate relative AFSB/AFGE Qsys windows after ATB1.
Does not generate Qsys, access MMIO, approve addresses or grant owner trust.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import xml.etree.ElementTree as ET
from prepare_overlay_qsys import derive as derive_overlay, MODULE as OLD, OFFSET as ATB, SPAN as ATB_SPAN, STAGE_A
from verify_extended_hps import require
ROOT=Path(__file__).resolve().parents[1]
MODULE="atlas_file_hps"
INSTANCE="file_windows"
COMPONENT="atlas_file_hps_windows"
AFSB=0x40400
AFGE=0x40800
SPAN_AFSB=256*4
SPAN_AFGE=32*4
WINDOWS={"AFSB":{"offset_bytes":AFSB,"span_bytes":SPAN_AFSB,"address_units":"WORDS"},
         "AFGE":{"offset_bytes":AFGE,"span_bytes":SPAN_AFGE,"address_units":"WORDS"}}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage_aperture():
    root=ET.parse(STAGE_A).getroot()
    require(AFSB%SPAN_AFSB==0 and AFGE%SPAN_AFGE==0 and ATB+ATB_SPAN<=AFSB and AFSB+SPAN_AFSB<=AFGE,"misaligned/overlapping file windows")
    for mod,iface in (("hps_0","h2f_lw_axi_master"),("hps_0_bridges","h2f_lw"),
                      ("hps_0_arm_a9_0","altera_axi_master"),("hps_0_arm_a9_1","altera_axi_master")):
        interfaces=root.findall(f".//module[@name='{mod}']/interface[@name='{iface}']")
        require(len(interfaces)==1,"missing/ambiguous Stage A master")
        blocks=interfaces[0].findall("memoryBlock");base=0;container=None
        if mod.startswith("hps_0_arm"):
            containers=[x for x in blocks if x.findtext("name")=="hps_0_bridges.axi_h2f_lw"]
            require(len(containers)==1,"missing/ambiguous LW aperture")
            container=containers[0];base=int(container.findtext("baseAddress"),0)
            require(int(container.findtext("span"),0)>=AFGE+SPAN_AFGE,"file windows outside LW aperture")
        bridges=[x for x in blocks if x.findtext("name")=="mm_bridge_0.s0"]
        require(len(bridges)==1 and int(bridges[0].findtext("baseAddress"),0)==base and int(bridges[0].findtext("span"),0)==ATB,"Stage A bridge changed")
        for b in blocks:
            if b is container:continue
            start=int(b.findtext("baseAddress"),0);span=int(b.findtext("span"),0)
            require(span>0 and start>=0 and start+span<=2**32,"invalid Stage A block")
            for w in WINDOWS.values():
                offset=base+w["offset_bytes"];size=w["span_bytes"]
                require(start+span<=offset or start>=offset+size,"relative file window collision "+str(b.findtext("name")))
    return sha(STAGE_A)
def derive(destination:Path):
    destination=destination.absolute()
    if destination.exists():raise FileExistsError(destination)
    evidence=stage_aperture()
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="atlas-file-source-",dir=destination.parent) as tmp:
        work=Path(tmp)/"source";derive_overlay(work)
        old=work/(OLD+".qsys");base_sha=sha(old);tree=ET.parse(old);q=tree.getroot()
        before={m.get("name"):ET.tostring(m) for m in q.findall("module")}
        require(INSTANCE not in before and not any(m.get("kind")==COMPONENT for m in q.findall("module")),"file component already exists")
        q.insert(list(q).index(q.find("connection")),ET.Element("module",{"name":INSTANCE,"kind":COMPONENT,"version":"1.0","enabled":"1"}))
        for bus,offset in (("afsb",AFSB),("afge",AFGE)):
            require(not any(i.get("name")=="file_"+bus for i in q.findall("interface")),"file export collision")
            q.insert(list(q).index(q.find("module")),ET.Element("interface",{"name":"file_"+bus,"internal":INSTANCE+"."+bus+"_link","type":"conduit","dir":"end"}))
        def connect(kind,start,end):
            c=ET.Element("connection",{"kind":kind,"version":"25.1","start":start,"end":end})
            q.insert(list(q).index(q.find("interconnectRequirement")),c);return c
        for bus,offset in (("afsb",AFSB),("afge",AFGE)):
            c=connect("avalon","hps_0.h2f_lw_axi_master",INSTANCE+"."+bus)
            for name,val in (("arbitrationPriority","1"),("baseAddress",f"0x{offset:08x}"),("defaultConnection","false")):
                ET.SubElement(c,"parameter",{"name":name,"value":val})
        connect("clock","clk_0.clk",INSTANCE+".clock_sink")
        connect("reset","clk_0.clk_reset",INSTANCE+".reset_sink")
        connect("reset","hps_0.h2f_reset",INSTANCE+".reset_sink")
        for p in q.findall("parameter"):
            if p.get("name")=="projectName":p.text=MODULE+".qpf"
        require(all(ET.tostring(q.find(f"module[@name='{name}']"))==data for name,data in before.items()),"base module changed")
        output=work/(MODULE+".qsys");tree.write(output,encoding="UTF-8",xml_declaration=True);old.unlink()
        (work/(OLD+".qpf")).unlink();(work/(OLD+".qsf")).unlink()
        (work/(OLD+"_source.json")).rename(work/"base_overlay_source.json")
        ip=work/"ip"/COMPONENT;ip.mkdir()
        sources=(COMPONENT+".sv",COMPONENT+"_hw.tcl")
        shutil.copyfile(ROOT/"Hardware"/sources[0],ip/sources[0])
        shutil.copyfile(ROOT/"Hardware/hps_extended"/sources[1],ip/sources[1])
        (work/(MODULE+".qpf")).write_text(f'QUARTUS_VERSION = "25.1"\nPROJECT_REVISION = "{MODULE}"\n')
        (work/(MODULE+".qsf")).write_text(f'set_global_assignment -name FAMILY "Cyclone V"\nset_global_assignment -name DEVICE 5CSEBA6U23I7\nset_global_assignment -name IP_SEARCH_PATHS "./ip/**/*"\nset_global_assignment -name QSYS_FILE {MODULE}.qsys\n')
        manifest={"status":"proposed_source_only_not_generated","system":MODULE,"component":COMPONENT,"instance":INSTANCE,
                  "windows":WINDOWS,"physical_access_allowed":False,"generated_review_required":True,
                  "stage_a_metadata_sha256":evidence,"base_overlay_source_sha256":base_sha,"qsys_source_sha256":sha(output),
                  "component_source_sha256":{n:sha(ip/n) for n in sources},"trusted_owner_and_rom_authority":"not supplied by this profile"}
        (work/(MODULE+"_source.json")).write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
        destination.mkdir(exist_ok=False)
        for p in work.iterdir():
            if p.is_dir():shutil.copytree(p,destination/p.name)
            else:shutil.copyfile(p,destination/p.name)
    print("PASS candidate relative file windows; Qsys not generated, no physical access authorized")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("destination",type=Path);a=p.parse_args();derive(a.destination)
