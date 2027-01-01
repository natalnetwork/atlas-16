#!/usr/bin/env python3
"""Private source-only AFSM v4 Quartus Map evidence kit.
No generated vendor bytes, Quartus execution, fit or physical access here.
"""
import argparse,hashlib,json,re,shutil,subprocess,tempfile,zipfile
from pathlib import Path
from generate_hps_full_board_project import render_qsf,render_sdc,source_paths,DOCUMENT_V4_ONLY
from prepare_file_document_continuity_board import TOP,MODULE,render
from review_full_file_qsys import review
from review_overlay_qsys_files import instances,one
from test_hps_ddr_board import declarations
from atlas_hps_lifetime_map import build_map

ROOT=Path(__file__).resolve().parents[1];HW=ROOT/'Hardware'
REV='atlas_document_v4_map';NAME='Atlas16-Document-v4-Map';NAME_R2=NAME+'-R2';NAME_R3=NAME+'-R3';NAME_R4=NAME+'-R4';NAME_R5=NAME+'-R5';NAME_R6=NAME+'-R6';NAME_R7=NAME+'-R7';NAME_R8=NAME+'-R8'
OUTDIR='output_files_DOCUMENT_V4_MAP'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def source_set(root):
    paths=source_paths();paths.pop('atlas_hps_ddr_board_top.sv')
    paths[TOP+'.sv']=root/(TOP+'.sv')
    for p in HW.glob('atlas_file_*.sv'):
        if p.name not in ('atlas_file_hps_windows.sv','atlas_file_admin_window.sv'):paths[p.name]=p
    for name in ('atlas_overlay_transport.sv','atlas_overlay_register_bridge_v2.sv','atlas_sha256_block.sv'):
        paths[name]=HW/name
    for name in DOCUMENT_V4_ONLY:paths[name]=HW/name
    paths['atlas_reflected_file_crc.sv']=HW/'experimental/atlas_reflected_file_crc.sv'
    require(not any(n.startswith('tb_') or 'fixture' in n for n in paths),'test/fixture RTL rejected')
    return dict(sorted(paths.items()))
def make_qsf(paths):
    q=render_qsf().replace('atlas_hps_ddr_board_top',TOP).replace('output_files_HPS_FULL',OUTDIR).replace('atlas_hps_full_fit.sdc',REV+'.sdc').replace('qsys/atlas_ddr_hps/synthesis/atlas_ddr_hps.qip',f'qsys/{MODULE}/synthesis/{MODULE}.qip')
    q=re.sub(r'^set_global_assignment -name SYSTEMVERILOG_FILE rtl/[^\n]+\n','',q,flags=re.M)
    q+='# AFSM v4 document diagnostic, analysis/synthesis only. No added timing exceptions.\n'
    q+=''.join(f'set_global_assignment -name SYSTEMVERILOG_FILE rtl/{n}\n' for n in paths)
    return q
READ_ME="""ATLAS16 DOCUMENT v4 – NUR ANALYSE & SYNTHESE

Dies ist ein neuer Atlas16-Quellstand mit sicherem Dokument-Dateidienst.
Weder der DE10-Nano noch USB/SD/Netzwerk werden benötigt.

1. ZIP in ~/Downloads entpacken; Terminal im neuen Ordner öffnen.
2. Ausführen:
     bash synth.sh "$HOME/Downloads/Atlas16-Document-Qsys/source"
   Der angegebene Pfad muss das frühere, bereits erzeugte Qsys-Verzeichnis
   mit atlas_file_document_hps.qsys und .sopcinfo enthalten. Falls anders,
   den Pfad anpassen. Qsys darf nicht neu erzeugt/überschrieben werden.
   Das Skript verifiziert alle Eingabedateien, kopiert sie in qsys/ und
   startet ausschließlich Quartus Analysis & Synthesis.
   Falls der frühere Ordner fehlt, funktioniert auch das ursprüngliche
   private Ergebnisarchiv direkt:
     bash synth.sh "$HOME/Downloads/Atlas16-Document-Qsys-Evidence.tar.gz"
   Keine vollständige Extraktion des Archivs erforderlich.
3. Ergebnis im selben neuen Ordner:
     Atlas16-Document-v4-Map-Evidence.tar.gz
   Bitte auch bei Fehlern genau dieses Archiv zurücksenden.

Keine FPGA-Programmierung, kein Bitstream, kein Fitter/TimeQuest.
Die aktuelle sichere Boot-/Treiber-Qualifikation ist separat offen.
Der HPS-HandOff und BSP sind noch nicht vollständig. Das mitgelieferte
collect_atlas_document_qts_bsp.py sammelt später gezielt die generierten
BSP-Dateien, sobald ein passender vollständiger BSP verfügbar ist.
Nicht versuchen, fehlende Herstellerdateien durch alte zu ersetzen.
"""
SHELL='''#!/usr/bin/env bash
# Analysis & Synthesis only; no physical operation.
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")"
source_dir="${1:-$HOME/Downloads/Atlas16-Document-Qsys/source}"
quartus_map="${QUARTUS_MAP:-$HOME/altera_lite/25.1std/quartus/bin/quartus_map}"
if [[ ! -x "$quartus_map" ]]; then echo "Quartus Map nicht gefunden: $quartus_map"; exit 2; fi
if [[ -e Atlas16-Document-v4-Map-Evidence.tar.gz || -e @OUT@ || -e evidence || -e qsys ]]; then echo "Bitte frisches Projektverzeichnis verwenden."; exit 2; fi
sha256sum --strict -c SOURCE-SHA256SUMS
python3 copy_qsys.py "$source_dir"
set +e
"$quartus_map" --read_settings_files=on --write_settings_files=off @REV@ -c @REV@ 2>&1 | tee map.log
rc=${PIPESTATUS[0]}
set -e
printf '%s\n' "$rc" > map.exit-code
mkdir evidence
cp map.log map.exit-code QSYS-SHA256SUMS SOURCE-SHA256SUMS map-review.json evidence/
set +e
sha256sum --strict -c SOURCE-SHA256SUMS > evidence/post-source-check.log 2>&1
printf '%s\n' "$?" > evidence/post-source-check.exit-code
(cd qsys && sha256sum --strict -c ../QSYS-SHA256SUMS) > evidence/post-qsys-check.log 2>&1
printf '%s\n' "$?" > evidence/post-qsys-check.exit-code
set -e
for n in @REV@.map.summary @REV@.map.rpt; do
    f="@OUT@/$n"
    [[ ! -f "$f" || -L "$f" ]] || cp -- "$f" evidence/
done
# Only a fixed handoff inventory, if the tool generated one already.
if [[ -d hps_isw_handoff && ! -L hps_isw_handoff ]]; then
    shopt -s nullglob
    dirs=(hps_isw_handoff/*)
    if [[ ${#dirs[@]} == 1 && -d "${dirs[0]}" && ! -L "${dirs[0]}" ]]; then
        mkdir evidence/handoff
        for n in sequencer_auto.h sequencer_defines.h sequencer_auto_ac_init.c sequencer_auto_inst_init.c; do
            f="${dirs[0]}/$n"; [[ ! -f "$f" || -L "$f" ]] || cp -- "$f" evidence/handoff/
        done
    fi
fi
tar -C evidence -czf Atlas16-Document-v4-Map-Evidence.tar.gz .
printf '\nAnalysis & Synthesis Exit-Code: %s\nErgebnis: %s/Atlas16-Document-v4-Map-Evidence.tar.gz\n' "$rc" "$PWD"
exit "$rc"
'''.replace('@OUT@',OUTDIR).replace('@REV@',REV)
def package(root,out,iv,r2=False):
    kit_name=NAME_R2 if r2 else NAME
    root=root.resolve(strict=True);require(not out.exists() and not out.is_symlink(),'refusing overwrite')
    result=review(root,continuity=True);require(result['physical_access_allowed'] is False and result['authority_proven'] is False,'review invalid')
    rawmap,map_info=build_map(root,continuity=True)
    source=(root/(TOP+'.sv')).read_text();require(source==render(),'board shell source drift')
    actual=(root/MODULE/'synthesis'/(MODULE+'.v')).read_text()
    ports=declarations(actual,MODULE);outer=declarations(source,TOP)
    base=(HW/'hps_ddr_board/atlas_hps_ddr_board_top.sv').read_text()
    require(outer==declarations(base,'atlas_hps_ddr_board_top'),'changed board pin signature')
    bind=one(instances(source,MODULE),'actual Qsys shell')[2]
    base_bind=one(instances(base,'atlas_ddr_hps'),'base Qsys shell')[2]
    require(set(bind)==set(ports),'generated port inventory differs')
    for n,v in base_bind.items():
        require(bind[n]==v,'base Qsys binding differs '+n)
        if n.startswith(('memory_','hps_0_hps_io_')):
            di,w=outer[v.split('[')[0].strip()];w=1 if '[' in v else w
            require(ports[n]==(di,w),'hard-I/O port mismatch '+n)
    for tool in ('test_full_board_project.py','test_full_board_pins.py'):
        subprocess.run(['python',str(ROOT/'Tools'/tool)],check=True)
    paths=source_set(root)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);work=d/kit_name;rtl=work/'rtl';rtl.mkdir(parents=True)
        for n,p in paths.items():shutil.copyfile(p,rtl/n)
        (work/(REV+'.qpf')).write_text(f'QUARTUS_VERSION = "25.1"\nPROJECT_REVISION = "{REV}"\n')
        (work/(REV+'.qsf')).write_text(make_qsf(paths));(work/(REV+'.sdc')).write_text(render_sdc())
        # Exact owner-generated declaration stub only; not vendor functionality.
        stub=d/'stub.v';stub.write_text('module '+MODULE+'(\n'+',\n'.join(f'{di} wire '+(f'[{w-1}:0] ' if w>1 else '')+n for n,(di,w) in ports.items())+'\n); endmodule\n')
        # Icarus compatibility alias for packed member in generated instance;
        # used only in structural fixture, delivered RTL stays byte exact.
        cpu=(rtl/'hack_cpu.sv').read_text();old='hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(c.comp),'
        require(cpu.count(old)==1,'Icarus alias anchor')
        alias=d/'hack_cpu.sv';alias.write_text(cpu.replace(old,'wire [5:0] store_comp=c.comp;\n        hack_alu store_alu(.x(reg_d),.y(reg_a),.comp(store_comp),'))
        iv=iv.resolve();sub=root/MODULE/'synthesis/submodules'
        r=subprocess.run([str(iv/'bin/iverilog'),'-B',str(iv/'lib/x86_64-linux-gnu/ivl'),'-g2012','-I',str(rtl),'-DATLAS_BEHAVIORAL_XSD_PHY','-s',TOP,'-o',str(d/'test.vvp'),str(stub),str(sub/'atlas_ne2000_cdc_mailbox.sv'),*map(str,sorted(p for p in rtl.glob('*.sv') if p.name!='hack_cpu.sv')),str(alias)],text=True,capture_output=True,timeout=120)
        require(r.returncode==0,r.stderr);require(not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',r.stderr),r.stderr)
        refs={root/n for n in result['referenced_file_sha256']}
        for rel in (MODULE+'.qsys',MODULE+'.sopcinfo',MODULE+'/synthesis/'+MODULE+'.qip'):refs.add(root/rel)
        refs.update(p for p in (root/'ip').rglob('*') if p.is_file())
        refs.update(p for p in (root/MODULE/'synthesis').rglob('*') if p.is_file())
        require(all(p.resolve().is_relative_to(root) and not p.is_symlink() and 0<p.stat().st_size<30_000_000 for p in refs),'unsafe generated inventory')
        (work/'QSYS-SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(root).as_posix()}\n' for p in sorted(refs)))
        summary={'status':'document_v4_analysis_only_kit','top':TOP,'revision':REV,
                 'map_only':True,'fit_allowed':False,'physical_access_allowed':False,'boot_qualified':False,
                 'generated_ports':len(ports),'rtl_files':len(paths),'qsys_files':len(refs),
                 'qmr2_generation_only_sha256':hashlib.sha256(rawmap).hexdigest(),
                 'board_shell_sha256':sha(root/(TOP+'.sv')),'qsys_source_sha256':sha(root/(MODULE+'.qsys')),
                 'structural_elaboration_only':True,'guard_source_sha256':sha(HW/'atlas_fpga_continuity_guard.sv'),'kit_name':kit_name}
        (work/'map-review.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
        shutil.copyfile(ROOT/'Tools/copy_atlas_document_qsys.py',work/'copy_qsys.py');(work/'synth.sh').write_text(SHELL.replace(NAME+'-Evidence.tar.gz',kit_name+'-Evidence.tar.gz'))
        (work/'START-HIER.txt').write_text(READ_ME.replace(NAME+'-Evidence.tar.gz',kit_name+'-Evidence.tar.gz') + ('\nR2: FPGA-Power-up-Korrektur; R1-Map nicht zum Fitter verwenden.\n' if r2 else ''))
        shutil.copyfile(ROOT/'Tools/collect_atlas_document_qts_bsp.py',work/'collect_atlas_document_qts_bsp.py')
        own=[p for p in work.rglob('*') if p.is_file()]
        (work/'SOURCE-SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(work).as_posix()}\n' for p in sorted(own)))
        subprocess.run(['python',str(work/'copy_qsys.py'),str(root)],cwd=work,check=True)
        for p in refs:require(sha(work/'qsys'/p.relative_to(root))==sha(p),'copy drift')
        shutil.rmtree(work/'qsys');subprocess.run(['bash','-n',str(work/'synth.sh')],check=True)
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for p in sorted(work.rglob('*')):
                if p.is_file():
                    info=zipfile.ZipInfo(kit_name+'/'+p.relative_to(work).as_posix(),(2026,12,31,0,0,0))
                    info.create_system=3;info.external_attr=(0o100755 if p.name=='synth.sh' else 0o100644)<<16
                    info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
        with zipfile.ZipFile(out) as z:require(z.testzip() is None,'archive damaged')
    print('PASS v4 exact generated-input structural review and analysis kit',summary);return summary
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('actual',type=Path);p.add_argument('out',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--r2',action='store_true');a=p.parse_args();package(a.actual,a.out,a.iverilog_root,a.r2)
