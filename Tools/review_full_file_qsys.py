#!/usr/bin/env python3
"""Combined generated source/inventory/metadata/top-HDL evidence gate.
No Tcl execution, Qsys generation, timing proof, device access or authority.
Unrecognized Quartus serialization is rejected pending independent review.
"""
import argparse,contextlib,hashlib,io,json,re,sys,tempfile
import xml.etree.ElementTree as ET
from pathlib import Path,PurePosixPath
from prepare_file_qsys import derive,MODULE
from review_overlay_qsys_files import metadata_review,hdl_review
from review_file_qsys import review as file_review
from verify_hps_ddr_generated import review as ddr_review
from verify_extended_hps import require
META={"IP_TOOL_NAME","IP_TOOL_VERSION","IP_TOOL_ENV","IP_TARGETED_DEVICE_FAMILY","IP_GENERATED_DEVICE_FAMILY",
      "IP_QSYS_MODE","IP_COMPONENT_NAME","IP_COMPONENT_DISPLAY_NAME","IP_COMPONENT_REPORT_HIERARCHY",
      "IP_COMPONENT_INTERNAL","IP_COMPONENT_VERSION","IP_COMPONENT_PARAMETER","IP_COMPONENT_AUTHOR",
      "IP_COMPONENT_DESCRIPTION","SLD_INFO","SYNTHESIS_ONLY_QIP"}
ROLES={
    "VERILOG_FILE":{".v"},"SYSTEMVERILOG_FILE":{".sv",".v"},"VHDL_FILE":{".vhd",".vhdl"},
    "SOURCE_FILE":{".v",".sv",".vhd",".vhdl",".c",".h",".xml",".txt",".dat",".hex",".mif"},
    "SDC_FILE":{".sdc"},"SOPCINFO_FILE":{".sopcinfo"},"SLD_FILE":{".regmap",".debuginfo",".sld"},
    "MISC_FILE":{".qsys",".cmp",".c",".h",".xml",".txt",".dat",".hex",".mif",".regmap",".debuginfo",".sopcinfo",".sv",".v"},
    "HPS_ISW_FILE":{".c",".h",".xml"},"TCL_FILE":{".tcl"},"HEX_FILE":{".hex"},"MIF_FILE":{".mif"}
}
# Treat QIP as data. The only permitted file expression is the exact
# vendor path-join form. No nested QIP, command substitution, continuation,
# shell expansion or extra assignment. Known vendor Tcl files are inventoried
# without execution; their contents and generated constraints remain a gate.
ATOM=r'(?:[A-Za-z0-9_:.{}=+/-]+|"[A-Za-z0-9_:.{}=+/,() -]+")'
OPT=r'(?:\s+-(?:entity|library|section_id|to|from)\s+'+ATOM+r')'
PREFIX=r'(?:set_global_assignment|set_instance_assignment)(?:'+OPT+r')*\s+-name\s+([A-Z_0-9]+)\s+'
SUFFIX=r'(?:'+OPT+r')*'
PATH_JOIN=r'\[file join \$::quartus\(qip_path\) "([A-Za-z0-9_./+\-]+)"\]'
FILE_RE=re.compile(PREFIX+PATH_JOIN+SUFFIX)
META_RE=re.compile(PREFIX+ATOM+SUFFIX)

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def qip_inventory(root,gen,qip):
    require(qip.is_file() and qip.stat().st_size<10_000_000,"missing/oversized QIP")
    refs={};hps_targets=set();partition_seen=False;lines=qip.read_text().splitlines();require(len(lines)<=100_000,"oversized QIP line count")
    module=re.escape(qip.stem)
    hps_loc=re.compile(r"set_instance_assignment -name HPS_LOCATION (PIN_P[0-9]+[AB][0-9]+T) -entity "+module+r"_hps_0 -to (hps_io\|border\|hps_io_[A-Za-z0-9_]+\[0\])")
    hps_block=re.compile(r"set_instance_assignment -name HPS_LOCATION (HPS(?:PERIPHERAL|INTERFACE)[A-Z0-9]+_X[0-9]+_Y[0-9]+_N[0-9]+) -entity ("+module+r"_hps_0_(?:hps_io_border|fpga_interfaces)) -to ([A-Za-z_][A-Za-z0-9_]*)")
    partition=f"set_instance_assignment -name hps_partition on -entity {qip.stem}_hps_0_hps_io_border -library {qip.stem}"
    vendor_scripts={"submodules/hps_sdram_p0_"+x+".tcl" for x in ("pin_map","report_timing","pin_assignments","parameters","report_timing_core","timing")}
    for idx,raw in enumerate(lines,1):
        line=raw.strip()
        if not line:continue
        if line.startswith("#"):
            require(not raw.rstrip().endswith("\\"),"QIP comment continuation");continue
        file=FILE_RE.fullmatch(line)
        if file:
            role,ref=file.groups();require(role in ROLES,"unsupported QIP file role "+role)
            p=PurePosixPath(ref);require(not p.is_absolute() and str(p)==ref,"noncanonical QIP reference")
            parts=list(p.parts)
            while parts and parts[0]=="..":parts.pop(0)
            require(parts and all(x not in (".","..") for x in parts),"noncanonical QIP path traversal")
            allowed=p.suffix.lower() in ROLES[role]
            if role=="TCL_FILE":allowed=ref in vendor_scripts
            elif role=="MISC_FILE" and p.suffix.lower()==".svd":allowed=ref==qip.stem+"_hps_0_hps.svd"
            elif role=="SOURCE_FILE" and p.suffix.lower()==".ppf":allowed=ref=="submodules/hps_sdram_p0.ppf"
            require(allowed,"wrong QIP extension or vendor file role for "+role)
            target=(gen/ref).resolve(strict=True)
            require(target.is_relative_to(root) and target.is_file() and target.stat().st_size<30_000_000,"untrusted/oversized QIP reference")
            rel=target.relative_to(root).as_posix()
            row=refs.setdefault(rel,{"path":target,"spelling":ref,"roles":[]})
            require(row["spelling"]==ref,"aliased QIP path")
            row["roles"].append(role)
        else:
            loc=hps_loc.fullmatch(line);block=hps_block.fullmatch(line)
            if loc or block:
                row=loc or block
                key=(qip.stem+"_hps_0",row[2]) if loc else (row[2],row[3])
                require(key not in hps_targets,"duplicate HPS location target");hps_targets.add(key)
            elif line==partition:
                require(not partition_seen,"duplicate HPS partition");partition_seen=True
            else:
                scalar=META_RE.fullmatch(line)
                require(scalar is not None and scalar[1] in META,f"unsupported QIP assignment or Tcl at line {idx}")
    require(refs and len(refs)<=4096 and sum(x["path"].stat().st_size for x in refs.values())<=512*1024*1024,"empty/oversized QIP inventory")
    for rel,row in refs.items():
        rr=row["roles"]
        if len(rr)>1:
            require(row["spelling"].startswith("submodules/") and row["spelling"].endswith((".pre.c",".pre.h",".pre.xml"))
                    and sorted(rr)==["HPS_ISW_FILE","MISC_FILE"],"unexpected duplicate QIP reference "+rel)
    return refs

def declarations(path):
    clean=re.sub(r"/\*.*?\*/|//[^\n]*","",path.read_text(),flags=re.S)
    return re.findall(r"\bmodule\s+([A-Za-z_]\w*)\b",clean)

def review(root:Path,admin=False,document=False,lifetime=False,continuity=False,document45=False):
    require(sum(map(bool,(admin,document,lifetime,continuity,document45)))<=1,"choose exactly one profile")
    document_mode=document or lifetime or continuity or document45
    if document45:
        from prepare_file_document_qsys import derive as original_qsys,MODULE as module_name
        from atlas_45mhz_profile import retime_qsys
        from review_document_file_qsys import review as windows_review
        def profile(dest):
            original_qsys(dest)
            q=dest/(module_name+'.qsys');ET.ElementTree(retime_qsys(ET.parse(q).getroot())).write(q,encoding='UTF-8',xml_declaration=True)
            m=dest/(module_name+'_source.json');meta=json.loads(m.read_text());meta.update(source_sha256=sha(q),source_clock_hz=45000000,clock_profile='document45_source_only');m.write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
    elif continuity:
        from prepare_file_document_continuity_board import derive as profile, MODULE as module_name
        from review_document_file_qsys import review as windows_review
    elif lifetime:
        from prepare_file_document_lifetime_board import derive as profile, MODULE as module_name
        from review_document_file_qsys import review as windows_review
    elif document:
        from prepare_file_document_board import derive as profile, MODULE as module_name
        from review_document_file_qsys import review as windows_review
    elif admin:
        from prepare_file_admin_profile import derive as profile, MODULE as module_name
        from review_admin_file_qsys import review as windows_review
    else:
        profile,module_name,windows_review=derive,MODULE,file_review
    require(not root.is_symlink(),"symlink profile root rejected")
    root=root.resolve(strict=True);require(root.is_dir(),"profile root must be a directory")
    if document_mode:
        from prepare_file_document_board import TOP as old_shell
        from prepare_file_document_lifetime_board import TOP as lifetime_shell
        from prepare_file_document_continuity_board import TOP as continuity_shell
        selected=continuity_shell if continuity else lifetime_shell if lifetime else old_shell
        for forbidden in ({old_shell,lifetime_shell,continuity_shell} if document45 else {old_shell,lifetime_shell,continuity_shell}-{selected}):
            require(not (root/(forbidden+".sv")).exists(),"conflicting document board shell")
    items=list(root.rglob("*"));require(len(items)<=25_000 and not any(p.is_symlink() for p in items),"unsafe/oversized profile tree")
    with tempfile.TemporaryDirectory(prefix="atlas-file-full-review-") as tmp:
        expected=Path(tmp)/"source"
        with contextlib.redirect_stdout(io.StringIO()):profile(expected)
        paths=[x.relative_to(expected) for x in expected.rglob("*") if x.is_file()]
        for rel in paths:
            p=root/rel;e=expected/rel;require(p.is_file() and p.stat().st_size==e.stat().st_size and p.read_bytes()==e.read_bytes(),"changed/missing canonical source "+str(rel))
        require({p.relative_to(root) for p in (root/"ip").rglob("*") if p.is_file()}==
                {p for p in paths if p.parts[0]=="ip"},"extra/missing IP source")
    gen=root/module_name/"synthesis";metadata=root/(module_name+".sopcinfo");top=gen/(module_name+".v");qip=gen/(module_name+".qip")
    require(metadata.is_file() and metadata.stat().st_size<20_000_000,"missing/oversized generated metadata")
    raw=metadata.read_bytes();require(b"<!DOCTYPE" not in raw.upper(),"unsafe generated metadata")
    file=windows_review(metadata,top)
    ddr=ddr_review(metadata,top,native_pointer=True,module_name=module_name)
    axi=metadata_review(ET.fromstring(raw))
    overlay=hdl_review(top,axi,module_name=module_name)
    require(file["fabric"]==overlay["fabric_instance"],"file/ATB1 fabric mismatch")
    refs=qip_inventory(root,gen,qip)
    def unique_role(path,role):
        rel=path.relative_to(root).as_posix()
        require(rel in refs and refs[rel]["roles"]==[role],"missing/wrong QIP role "+rel)
    unique_role(top,"VERILOG_FILE")
    unique_role(metadata,"SOPCINFO_FILE")
    unique_role(root/(module_name+".qsys"),"MISC_FILE")
    canonical={}
    declared={module_name:top}
    actual_fabric=gen/"submodules"/(module_name+"_"+file["fabric"]+".v")
    if actual_fabric.exists():
        unique_role(actual_fabric,"VERILOG_FILE")
        declared[module_name+"_"+file["fabric"]]=actual_fabric
    for path in sorted((root/"ip").rglob("*.sv")):
        actual=gen/"submodules"/path.name
        require(actual.is_file() and actual.stat().st_size==path.stat().st_size and actual.read_bytes()==path.read_bytes(),"missing/stale generated custom RTL "+path.name)
        unique_role(actual,"SYSTEMVERILOG_FILE")
        require(path.name not in canonical,"duplicate custom RTL basename")
        canonical[path.name]=sha(actual)
        names=declarations(path);require(names,"custom RTL lacks module declaration")
        for n in names:
            require(n not in declared,"duplicate trusted module "+n);declared[n]=actual
    require(len(canonical)==(8 if admin or document_mode else 7),"incomplete custom source inventory")
    # Reject a second declaration of a protected module anywhere in a
    # referenced HDL file. This is not a vendor fabric semantic audit.
    found={k:[] for k in declared}
    for row in refs.values():
        p=row["path"]
        if p.suffix.lower() in (".v",".sv"):
            for name in declarations(p):
                if name in found:found[name].append(p)
        elif p.suffix.lower() in (".vhd",".vhdl"):
            for n in re.findall(r"\bentity\s+([A-Za-z_]\w*)\s+is\b",p.read_text(),flags=re.I):
                require(n.lower() not in {x.lower() for x in declared},"VHDL shadows protected module "+n)
    for name,p in declared.items():require(found[name]==[p],"missing/shadowed protected module "+name)
    return {"status":"full_document45_generated_inventory_review_only" if document45 else "full_document_continuity_generated_inventory_review_only" if continuity else "full_document_lifetime_generated_inventory_review_only" if lifetime else ("full_document_generated_inventory_review_only" if document else ("full_afsm_generated_inventory_review_only" if admin else "full_file_generated_inventory_review_only")),"relative_windows":file["relative_windows"],
            "fabric":file["fabric"],"existing_mailbox_abi":ddr["mailbox_abi"],"native_ddr_data_width":ddr["native_data_width"],
            "custom_source_sha256":canonical,"reviewed_qip_sha256":sha(qip),
            "referenced_file_sha256":{rel:sha(row["path"]) for rel,row in sorted(refs.items())},
            "native_axi_wire_count":overlay["native_axi_wire_count"],
            "generated_constraints_review_required":True,"vendor_tcl_executed":False,"generated_axi_completion_proven":False,
            "upstream_drained_proven":False,"authority_proven":False,"physical_access_allowed":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("qsys_root",type=Path);p.add_argument("--admin",action="store_true");p.add_argument("--document",action="store_true");p.add_argument("--lifetime",action="store_true");p.add_argument("--continuity",action="store_true");a=p.parse_args()
    try:print(json.dumps(review(a.qsys_root,admin=a.admin,document=a.document,lifetime=a.lifetime,continuity=a.continuity),indent=2,sort_keys=True))
    except (ValueError,OSError,TypeError,ET.ParseError) as e:sys.exit("FAIL: "+str(e))
