#!/usr/bin/env python3
"""Private portable fit-only board package using user-provided generated Qsys.

Does not generate or upload a bitstream. Never publish vendor-generated
source, the incoming archive, or boot/physical data to the repository.
"""
from pathlib import Path
import argparse,hashlib,subprocess,sys,tempfile,shutil,re,zipfile
from verify_hps_ddr_generated import review
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('generated_root',type=Path);p.add_argument('output_zip',type=Path);a=p.parse_args()
    root=a.generated_root.resolve(strict=True);out=a.output_zip.absolute();assert not out.exists(),'refusing to overwrite package'
    stem=root/'atlas_ddr_hps';synth=stem/'synthesis';v=synth/'atlas_ddr_hps.v';meta=root/'atlas_ddr_hps.sopcinfo'
    result=review(meta,v);assert not result['physical_access_allowed']
    hw=ROOT/'Hardware';board=hw/'hps_ddr_selftest'
    for name,reference in [('atlas_hps_ddr_guard.sv',hw/'atlas_hps_ddr_guard.sv'),('atlas_hps_ddr_backend.sv',hw/'atlas_hps_ddr_backend.sv'),('atlas_hps_avalon_agent.sv',hw/'hps_extended/atlas_hps_avalon_agent.sv')]:
        assert (synth/'submodules'/name).read_bytes()==reference.read_bytes(),f'stale generated {name}'
    subprocess.run([sys.executable,str(ROOT/'Tools/test_hps_ddr_board.py'),str(v)],check=True)
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)/'Atlas-16-HPS-DDR-Diag-Fit';work.mkdir();rtl=work/'rtl';rtl.mkdir();qsys=work/'qsys';qsys.mkdir()
        for name in ('hps_ddr_diag.qpf','hps_ddr_diag.qsf','hps_ddr_diag.sdc'):
            shutil.copyfile(board/name,work/name)
        qsf=(work/'hps_ddr_diag.qsf').read_text()
        for name in re.findall(r'^set_global_assignment -name SYSTEMVERILOG_FILE rtl/(\S+)$',qsf,re.M):
            candidates=[p for p in (board/name,hw/name,hw/'video_selftest'/name) if p.is_file()]
            assert len(candidates)==1,(name,candidates);shutil.copyfile(candidates[0],rtl/name)
        for name in ('atlas_ddr_hps.qsys','atlas_ddr_hps.sopcinfo'):shutil.copyfile(root/name,qsys/name)
        generated=qsys/'atlas_ddr_hps';generated.mkdir()
        shutil.copyfile(stem/'atlas_ddr_hps.cmp',generated/'atlas_ddr_hps.cmp')
        assert not any(x.is_symlink() for x in synth.rglob('*'))
        shutil.copytree(synth,generated/'synthesis')
        qip=generated/'synthesis/atlas_ddr_hps.qip'
        refs=re.findall(r'\[file join \$::quartus\(qip_path\) "([^"]+)"\]',qip.read_text())
        assert refs and all((qip.parent/x).resolve().is_relative_to(qsys) and (qip.parent/x).exists() for x in refs),'broken/untrusted QIP paths'
        (work/'START-HIER.txt').write_text('''ATLAS-16 HPS-DDR3 DIAGNOSTIK - NUR KOMPILIERUNG UND TIMING\n\nBeim Build wird keine Hardware programmiert. Dieser separate Test\nenthält die tatsächlich erzeugte HPS-Qsys-Schnittstelle, den 128-MiB\nRAM-Scanner und die HDMI-Statusanzeige. Er startet ohne ARM und START\nkeinen DDR-Zugriff. Boot-/Reservierungsnachweis ist noch erforderlich.\n\n1. ZIP in neuen leeren Ordner entpacken.\n2. Terminal in Atlas-16-HPS-DDR-Diag-Fit öffnen.\n3. quartus_sh --flow compile hps_ddr_diag 2>&1 | tee compile.log\n   Falls quartus_sh nicht im PATH liegt: absoluten Quartus-Pfad verwenden.\n4. output_files_HPS_DDR_DIAG als ZIP schicken, bei Fehler compile.log.\n\nKEIN SOF laden, KEIN JTAG Program/Configure, KEIN Flash, KEINE\nHPS-Register schreiben. Zuerst tatsächliche Pin-/Timingprüfung.\nDer externe XSD-Speicher ist nicht erforderlich und soll nicht gesteckt sein.\n''')
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(work.rglob('*')):
                if f.is_file():z.write(f,f.relative_to(work.parent))
        with zipfile.ZipFile(out) as z:assert z.testzip() is None
    digest=hashlib.sha256(out.read_bytes()).hexdigest();print('PASS portable private fit-only package',out.name,out.stat().st_size,digest)
if __name__=='__main__':main()
