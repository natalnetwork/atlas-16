#!/usr/bin/env python3
"""Private source-only Quartus Analysis & Synthesis kit for reviewed AFSM.

No Quartus executable is run here. The owner provides the exact generated
Qsys directory locally. The kit contains no vendor generated HDL, bitstream,
driver, physical access or fitter authorization.
"""
import argparse,hashlib,json,re,shutil,subprocess,tempfile,zipfile
from pathlib import Path
from generate_hps_full_board_project import render_qsf,render_sdc,source_paths
from prepare_file_admin_profile import MODULE,TOP,render
from review_full_file_qsys import review
from review_overlay_qsys_files import instances,one
from test_hps_ddr_board import declarations
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/"Hardware"
REV="atlas_afsm_map";NAME="Atlas16-AFSM-Map-R2"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def source_set(root):
    paths=source_paths()
    paths.pop("atlas_hps_ddr_board_top.sv")
    paths[TOP+".sv"]=root/(TOP+".sv")
    for p in HW.glob("atlas_file_*.sv"):
        if p.name not in ("atlas_file_hps_windows.sv","atlas_file_admin_window.sv"):
            paths[p.name]=p
    for name in ("atlas_overlay_transport.sv","atlas_overlay_register_bridge_v2.sv","atlas_sha256_block.sv"):
        paths[name]=HW/name
    paths["atlas_reflected_file_crc.sv"]=HW/"experimental/atlas_reflected_file_crc.sv"
    return dict(sorted(paths.items()))
def make_qsf(paths):
    q=render_qsf()
    q=q.replace("atlas_hps_ddr_board_top",TOP).replace("output_files_HPS_FULL","output_files_AFSM_MAP").replace("atlas_hps_full_fit.sdc",REV+".sdc").replace("qsys/atlas_ddr_hps/synthesis/atlas_ddr_hps.qip",f"qsys/{MODULE}/synthesis/{MODULE}.qip")
    q=re.sub(r"^set_global_assignment -name SYSTEMVERILOG_FILE rtl/[^\n]+\n","",q,flags=re.M)
    q+="# Explicit AFSM source candidate; SHA stream experiment is not included.\n"
    q+="".join(f"set_global_assignment -name SYSTEMVERILOG_FILE rtl/{n}\n" for n in paths)
    return q
COPY_SCRIPT='''#!/usr/bin/env python3
import hashlib,stat,sys
from pathlib import Path,PurePosixPath
src=Path(sys.argv[1]).resolve(strict=True)
dst=Path("qsys")
if dst.exists():raise SystemExit("qsys existiert schon. Bitte neues entpacktes Projekt verwenden.")
manifest=Path("QSYS-SHA256SUMS").read_text().splitlines()
rows=[]
for line in manifest:
    digest,name=line.split("  ",1);rel=PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts or str(rel)!=name:raise SystemExit("Ungueltiger Pfad")
    p=src.joinpath(*rel.parts)
    if any((src.joinpath(*rel.parts[:i])).is_symlink() for i in range(1,len(rel.parts)+1)):raise SystemExit("Symlink nicht erlaubt: "+name)
    if not p.is_file() or p.stat().st_size>30_000_000:raise SystemExit("Datei fehlt/zu gross: "+name)
    data=p.read_bytes()
    if hashlib.sha256(data).hexdigest()!=digest:raise SystemExit("Qsys weicht ab: "+name)
    rows.append((rel,data))
if len(rows)!=len({p for p,_ in rows}) or sum(len(b) for _,b in rows)>100_000_000:raise SystemExit("Ungueltiges Manifest")
dst.mkdir()
for rel,data in rows:
    p=dst.joinpath(*rel.parts);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
print("PASS: "+str(len(rows))+" gepruefte Qsys-Dateien in das neue Projekt kopiert.")
'''
SHELL='''#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source_dir="${1:-$HOME/Downloads/Atlas16-AFSM-Qsys/source}"
quartus_map="${QUARTUS_MAP:-$HOME/altera_lite/25.1std/quartus/bin/quartus_map}"
if [[ ! -x "$quartus_map" ]]; then echo "Quartus Map nicht gefunden: $quartus_map"; exit 2; fi
if [[ -e Atlas16-AFSM-Map-Evidence.tar.gz || -e output_files_AFSM_MAP ]]; then echo "Bitte frisches Projektverzeichnis verwenden."; exit 2; fi
sha256sum --strict -c SOURCE-SHA256SUMS
python3 copy_qsys.py "$source_dir"
set +e
"$quartus_map" --read_settings_files=on --write_settings_files=off atlas_afsm_map -c atlas_afsm_map 2>&1 | tee map.log
rc=${PIPESTATUS[0]}
set -e
printf '%s\n' "$rc" > map.exit-code
mkdir -p evidence
cp map.log map.exit-code QSYS-SHA256SUMS SOURCE-SHA256SUMS evidence/
if [[ -d output_files_AFSM_MAP ]]; then
    find output_files_AFSM_MAP -maxdepth 1 -type f \\( -name '*.map.rpt' -o -name '*.map.summary' \\) -exec cp -- {} evidence/ \\;
fi
tar -C evidence -czf Atlas16-AFSM-Map-Evidence.tar.gz .
printf '\nAnalysis & Synthesis Exit-Code: %s\nBitte Atlas16-AFSM-Map-Evidence.tar.gz zurueckschicken. Kein Fitter/Programmer gestartet.\n' "$rc"
exit "$rc"
'''
def package(root,out,iv):
    root=root.resolve(strict=True);require(not out.exists(),"refusing overwrite")
    result=review(root,admin=True);require(not result["physical_access_allowed"],"review authority invalid")
    source=(root/(TOP+".sv")).read_text();require(source==render(),"board shell source drift")
    actual=(root/MODULE/"synthesis"/(MODULE+".v")).read_text()
    ports=declarations(actual,MODULE);outer=declarations(source,TOP)
    base=(HW/"hps_ddr_board/atlas_hps_ddr_board_top.sv").read_text()
    require(outer==declarations(base,"atlas_hps_ddr_board_top"),"changed board ports")
    bind=one(instances(source,MODULE),"actual Qsys shell")[2]
    base_bind=one(instances(base,"atlas_ddr_hps"),"base Qsys shell")[2]
    require(set(bind)==set(ports),"generated port inventory differs")
    for n,v in base_bind.items():
        require(bind[n]==v,"base board Qsys binding differs "+n)
        if n.startswith(("memory_","hps_0_hps_io_")):
            di,w=outer[v.split("[")[0].strip()];w=1 if "[" in v else w
            require(ports[n]==(di,w),"hard-I/O port mismatch "+n)
    for tool in ("test_full_board_project.py","test_full_board_pins.py"):
        subprocess.run(["python",str(ROOT/"Tools"/tool)],check=True)
    paths=source_set(root)
    require("atlas_sha256_stream.sv" not in paths and not any("fixture" in n or n.startswith("tb_") for n in paths),"unexpected experiment/fixture")
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);work=d/NAME;rtl=work/"rtl";rtl.mkdir(parents=True)
        for n,p in paths.items():shutil.copyfile(p,rtl/n)
        qsf=make_qsf(paths)
        (work/(REV+".qpf")).write_text(f'QUARTUS_VERSION = "25.1"\nPROJECT_REVISION = "{REV}"\n')
        (work/(REV+".qsf")).write_text(qsf)
        (work/(REV+".sdc")).write_text(render_sdc())
        # Exact owner-generated declaration stub only; not vendor functionality.
        stub=d/"stub.v";stub.write_text("module "+MODULE+"(\n"+",\n".join(f"{di} wire "+(f"[{w-1}:0] " if w>1 else "")+n for n,(di,w) in ports.items())+"\n); endmodule\n")
        iv=iv.resolve()
        r=subprocess.run([str(iv/"bin/iverilog"),"-B",str(iv/"lib/x86_64-linux-gnu/ivl"),"-g2012","-I",str(rtl),"-DATLAS_BEHAVIORAL_XSD_PHY","-s",TOP,"-o",str(d/"test.vvp"),str(stub),str(root/MODULE/"synthesis"/"submodules"/"atlas_ne2000_cdc_mailbox.sv"),*map(str,rtl.glob("*.sv"))],text=True,capture_output=True,timeout=120)
        require(r.returncode==0,r.stderr);require(not re.search(r"Port \d+ .*expects|not a port|Padding|Pruning",r.stderr),r.stderr)
        print(f"PASS {len(ports)} actual Qsys ports, {len(paths)} source files, exact board pins, stub elaboration only",flush=True)
        # Exact generated inventory plus the canonical original Qsys/IP.
        # This file list contains relative paths and SHA only, never vendor bytes.
        refs={root/n for n in result["referenced_file_sha256"]}
        for rel in (MODULE+".qsys",MODULE+".sopcinfo"):
            refs.add(root/rel)
        refs.add(root/MODULE/"synthesis"/(MODULE+".qip"))
        refs.update(p for p in (root/"ip").rglob("*") if p.is_file())
        # Some vendor IP reports refer to auxiliary local synthesis files.
        refs.update(p for p in (root/MODULE/"synthesis").rglob("*") if p.is_file())
        require(all(p.resolve().is_relative_to(root) and not p.is_symlink() and p.stat().st_size<30_000_000 for p in refs),"unsafe Qsys source inventory")
        (work/"QSYS-SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(root).as_posix()}\n" for p in sorted(refs)))
        (work/"copy_qsys.py").write_text(COPY_SCRIPT)
        (work/"synth.sh").write_text(SHELL)
        (work/"START-HIER.txt").write_text("""ATLAS16 AFSM – NUR ANALYSE & SYNTHESE\n
1. ZIP in ~/Downloads entpacken; dort in Atlas16-AFSM-Map-R2 wechseln.
2. bash synth.sh
   Falls das Qsys-Verzeichnis woanders ist:
   bash synth.sh /pfad/zu/Atlas16-AFSM-Qsys/source
3. Atlas16-AFSM-Map-Evidence.tar.gz zurueckschicken, auch bei Fehlern.

Das Skript prueft die bereits erzeugten Qsys-Dateien gegen die von Dir
uebermittelten SHA-256-Werte und kopiert sie. Der neue Gesamtentwurf
(CPU/ROM/DDR/Dateidienste/AFSM) wird nur mit quartus_map analysiert.
Erster Build bewusst ohne 720p-/Audio-PLL, keine neue SHA-Stream-Hardware.
Keine Verbindung zum FPGA noetig, kein Fitter, kein Programmer/Flash.
Die physische HPS-Treiber-/Dateisystemfreigabe bleibt separat offen.
""")
        own=[p for p in work.rglob("*") if p.is_file() and p.name!="SOURCE-SHA256SUMS"]
        (work/"SOURCE-SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(work).as_posix()}\n" for p in sorted(own)))
        # Dry run copy and parser with actual input but never actual Quartus.
        subprocess.run(["python",str(work/"copy_qsys.py"),str(root)],cwd=work,check=True)
        for p in refs:require(sha(work/"qsys"/p.relative_to(root))==sha(p),"copy drift")
        shutil.rmtree(work/"qsys")
        subprocess.run(["bash","-n",str(work/"synth.sh")],check=True)
        require("quartus_map" in SHELL and "quartus_pgm" not in SHELL and "quartus_fit" not in SHELL and "--flow compile" not in SHELL,"unexpected command")
        with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
            for p in sorted(work.rglob("*")):
                if p.is_file():z.write(p,NAME+"/"+p.relative_to(work).as_posix())
        with zipfile.ZipFile(out) as z:
            require(z.testzip() is None and not any("/qsys/" in n or n.endswith((".sof",".rbf",".vvp")) for n in z.namelist()),"vendor/bitstream or corrupt ZIP")
            for p in work.rglob("*"):
                if p.is_file():require(z.read(NAME+"/"+p.relative_to(work).as_posix())==p.read_bytes(),"ZIP readback mismatch")
        print("PASS private source-only analysis kit",out.name,out.stat().st_size,sha(out))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("reviewed_root",type=Path);p.add_argument("zip",type=Path);p.add_argument("--iverilog-root",type=Path,required=True);a=p.parse_args()
    package(a.reviewed_root,a.zip.absolute(),a.iverilog_root)
if __name__=="__main__":main()
