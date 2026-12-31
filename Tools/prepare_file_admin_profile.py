#!/usr/bin/env python3
"""Separate AFSM source candidate; never produces a fit/programming project.
Actual Qsys generation/review and protected host driver remain mandatory.
"""
import argparse,hashlib,json,shutil,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_file_qsys import derive as files, MODULE as OLD, AFGE,SPAN_AFGE,STAGE_A
from prepare_file_board_shell import (render as old_shell,TOP as OLD_TOP,PROVIDER,
    replace_once,wire,bindings)
from review_overlay_qsys_files import instances,one
from review_file_qsys import roles
from verify_extended_hps import require
ROOT=Path(__file__).resolve().parents[1]
MODULE="atlas_file_admin_hps"
TOP="atlas_file_admin_board_top"
INSTANCE="file_admin_window"
COMPONENT="atlas_file_admin_window"
OFFSET=AFGE+SPAN_AFGE
SPAN=128
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage_aperture():
    root=ET.parse(STAGE_A).getroot()
    require(OFFSET%SPAN==0 and OFFSET>=AFGE+SPAN_AFGE,"AFSM relative alignment")
    for mod,iface in (("hps_0","h2f_lw_axi_master"),("hps_0_bridges","h2f_lw"),
         ("hps_0_arm_a9_0","altera_axi_master"),("hps_0_arm_a9_1","altera_axi_master")):
        i=one(root.findall(f".//module[@name='{mod}']/interface[@name='{iface}']"),mod)
        blocks=i.findall("memoryBlock");base=0;container=None
        if mod.startswith("hps_0_arm"):
            container=one([b for b in blocks if b.findtext("name")=="hps_0_bridges.axi_h2f_lw"],mod+" LW")
            base=int(container.findtext("baseAddress"),0)
            require(int(container.findtext("span"),0)>=OFFSET+SPAN,"AFSM outside LW container")
        for b in blocks:
            if b is container:continue
            start=int(b.findtext("baseAddress"),0);span=int(b.findtext("span"),0)
            require(span>0 and (start+span<=base+OFFSET or start>=base+OFFSET+SPAN),"AFSM Stage A collision")
    return sha(STAGE_A)
def render():
    s=old_shell()
    s=replace_once(s,"// SOURCE ONLY: independent trusted supervisor provider intentionally missing.\n// Do not fit/program or assign authority signals to physical pins.",
       "// SOURCE ONLY: typed AFSM provider. Protected HPS-only driver and generated review absent.\n// No fit, programming or physical MMIO.")
    s=replace_once(s,"module "+OLD_TOP+" #(","module "+TOP+" #(")
    s=replace_once(s,OLD+" hps_sys(",MODULE+" hps_sys(")
    s=replace_once(s,"assign services_reset=!file_board_ready;","assign services_reset=!file_board_ready||file_admin_reset;")
    p=one(instances(s,PROVIDER),"previous provider")[2]
    old=bindings(p)
    for name in ("overlay_host_armed","overlay_host_drained","overlay_host_protocol_fault","loader_digest"):
        del p[name]
    p.update({"owner_"+n:"file_owner_"+n for n in ("boot","lease","id")})
    p.update({"avs_"+r:"file_admin_"+r for r in roles(5)})
    declare="\n".join(wire("file_admin_"+r,w) for r,(_,w) in roles(5).items())+"\n"+wire("file_admin_reset")
    s=replace_once(s,"    // Deliberately unresolved: real independent durable authority, not a physical I/O pin or MMIO bit.\n    "+PROVIDER+" authority_provider(\n"+old+"\n    );",
        declare+"\n    // Typed supervisor, no raw authority pins or guest access.\n    atlas_file_supervisor_mmio authority_provider(\n"+bindings(p)+"\n    );")
    # Declaration is inserted before the ready/reset assignment so no
    # implicit one-bit net is created by a forward reference.
    s=replace_once(s,declare+"\n","")
    s=replace_once(s,"    assign file_board_ready=",declare+"\n    assign file_board_ready=")
    q=one(instances(s,MODULE),"new Qsys")[2]
    require(q["file_afge_waitrequest"]=="file_afge_waitrequest","prior Qsys anchor")
    qextra={"file_admin_"+r:"file_admin_"+r for r in (*roles(5),"reset")}
    s=replace_once(s,"        .file_afge_waitrequest(file_afge_waitrequest)\n    );",
        "        .file_afge_waitrequest(file_afge_waitrequest),\n"+bindings(qextra)+"\n    );")
    return s
def derive(destination:Path):
    dest=destination.absolute()
    if dest.exists():raise FileExistsError(dest)
    evidence=stage_aperture();dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="atlas-file-admin-",dir=dest.parent) as tmp:
        work=Path(tmp)/"source";files(work)
        old=work/(OLD+".qsys");base_sha=sha(old);tree=ET.parse(old);q=tree.getroot()
        before={m.get("name"):ET.tostring(m) for m in q.findall("module")}
        require(INSTANCE not in before and not any(m.get("kind")==COMPONENT for m in q.findall("module")),"duplicate AFSM component")
        require(not any(m.get("name")=="file_admin" for m in q.findall("interface")),"duplicate AFSM export")
        q.insert(list(q).index(q.find("connection")),ET.Element("module",{"name":INSTANCE,"kind":COMPONENT,"version":"1.0","enabled":"1"}))
        q.insert(list(q).index(q.find("module")),ET.Element("interface",{"name":"file_admin","internal":INSTANCE+".device","type":"conduit","dir":"end"}))
        def connect(kind,start,end):
            c=ET.Element("connection",{"kind":kind,"version":"25.1","start":start,"end":end})
            q.insert(list(q).index(q.find("interconnectRequirement")),c);return c
        c=connect("avalon","hps_0.h2f_lw_axi_master",INSTANCE+".slave")
        for name,value in (("arbitrationPriority","1"),("baseAddress",f"0x{OFFSET:08x}"),("defaultConnection","false")):
            ET.SubElement(c,"parameter",{"name":name,"value":value})
        connect("clock","clk_0.clk",INSTANCE+".clock_sink")
        connect("reset","clk_0.clk_reset",INSTANCE+".reset_sink")
        connect("reset","hps_0.h2f_reset",INSTANCE+".reset_sink")
        for p in q.findall("parameter"):
            if p.get("name")=="projectName":p.text=MODULE+".qpf"
        require(all(ET.tostring(q.find(f"module[@name='{n}']"))==v for n,v in before.items()),"base module changed")
        output=work/(MODULE+".qsys");tree.write(output,encoding="UTF-8",xml_declaration=True);old.unlink()
        (work/(OLD+".qpf")).unlink();(work/(OLD+".qsf")).unlink()
        (work/(OLD+"_source.json")).rename(work/"base_file_source.json")
        ip=work/"ip"/COMPONENT;ip.mkdir()
        shutil.copyfile(ROOT/"Hardware"/(COMPONENT+".sv"),ip/(COMPONENT+".sv"))
        shutil.copyfile(ROOT/"Hardware/hps_extended"/(COMPONENT+"_hw.tcl"),ip/(COMPONENT+"_hw.tcl"))
        # Only Qsys source, not a board build project. Provider separately
        # emitted so the candidate top can be examined independently.
        (work/(TOP+".sv")).write_text(render())
        shutil.copyfile(ROOT/"Hardware/atlas_file_supervisor_mmio.sv",work/"atlas_file_supervisor_mmio.sv")
        manifest={"status":"source_only_afsm_protected_transport_unverified","system":MODULE,"component":COMPONENT,
          "relative_offset_bytes":OFFSET,"span_bytes":SPAN,"stage_a_metadata_sha256":evidence,"base_qsys_sha256":base_sha,
          "source_sha256":sha(output),"board_shell_sha256":sha(work/(TOP+".sv")),
          "provider_sha256":sha(work/"atlas_file_supervisor_mmio.sv"),"physical_access_allowed":False,"fit_allowed":False,
          "protected_driver_supplied":False,"generated_review_complete":False}
        (work/(MODULE+"_source.json")).write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
        dest.mkdir(exist_ok=False)
        for p in work.iterdir():
            if p.is_dir():shutil.copytree(p,dest/p.name)
            else:shutil.copyfile(p,dest/p.name)
    print("PASS AFSM source-only relative profile; no generated review, privileged driver, fit or hardware access")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("destination",type=Path);a=p.parse_args();derive(a.destination)
