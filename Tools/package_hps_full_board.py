#!/usr/bin/env python3
"""Private full-board video-first FIT-ONLY package.
Use only owner-supplied generated Qsys; never publish its contents.
"""
from pathlib import Path
import argparse,hashlib,shutil,subprocess,sys,tempfile,re,zipfile
from verify_hps_ddr_generated import review
from generate_hps_full_board_project import render_qsf,render_sdc,QPF,source_paths,render_wide_qsf,render_wide_sdc,WIDE_QPF,render_native_qsf,render_native_sdc,NATIVE_QPF
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('generated_root',type=Path);p.add_argument('output_zip',type=Path);profiles=p.add_mutually_exclusive_group();profiles.add_argument('--wide',action='store_true',help='separate 720x480 fit-only project, owner must generate PLL');profiles.add_argument('--native',action='store_true',help='separate native 720p/HDMI audio fit-only project, owner must supply both PLLs');a=p.parse_args()
    root=a.generated_root.resolve(strict=True);out=a.output_zip.absolute()
    require(not out.exists(),'refusing to overwrite package')
    stem=root/'atlas_ddr_hps';synth=stem/'synthesis';v=synth/'atlas_ddr_hps.v'
    result=review(root/'atlas_ddr_hps.sopcinfo',v);require(not result['physical_access_allowed'],'generated metadata must not grant access')
    for name,reference in [('atlas_hps_ddr_guard.sv',HW/'atlas_hps_ddr_guard.sv'),('atlas_hps_ddr_backend.sv',HW/'atlas_hps_ddr_backend.sv'),('atlas_hps_avalon_agent.sv',HW/'hps_extended/atlas_hps_avalon_agent.sv')]:
        require((synth/'submodules'/name).read_bytes()==reference.read_bytes(),'stale generated '+name)
    require(not any(x.is_symlink() for x in synth.rglob('*')),'unsafe generated link')
    subprocess.run([sys.executable,str(ROOT/'Tools/test_full_board_project.py')],check=True)
    subprocess.run([sys.executable,str(ROOT/'Tools/test_full_board_pins.py')],check=True)
    subprocess.run([sys.executable,str(ROOT/'Tools/test_hps_ddr_board.py'),str(v)],check=True)
    if a.wide:subprocess.run([sys.executable,str(ROOT/'Tools/test_wide_board_project.py')],check=True)
    if a.native:subprocess.run([sys.executable,str(ROOT/'Tools/test_native_board_project.py')],check=True)
    package_name='Atlas-16-HPS-Native-Fit' if a.native else 'Atlas-16-HPS-Wide-Fit' if a.wide else 'Atlas-16-HPS-Full-Fit'
    revision='atlas_hps_native_fit' if a.native else 'atlas_hps_wide_fit' if a.wide else 'atlas_hps_full_fit'
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)/package_name;rtl=work/'rtl';qsys=work/'qsys';rtl.mkdir(parents=True);qsys.mkdir()
        (work/(revision+'.qsf')).write_text(render_native_qsf() if a.native else render_wide_qsf() if a.wide else render_qsf())
        (work/(revision+'.sdc')).write_text(render_native_sdc() if a.native else render_wide_sdc() if a.wide else render_sdc())
        (work/(revision+'.qpf')).write_text(NATIVE_QPF if a.native else WIDE_QPF if a.wide else QPF)
        for n,src in source_paths(native=a.native).items():shutil.copyfile(src,rtl/n)
        for name in ('atlas_ddr_hps.qsys','atlas_ddr_hps.sopcinfo'):shutil.copyfile(root/name,qsys/name)
        generated=qsys/'atlas_ddr_hps';generated.mkdir()
        shutil.copyfile(stem/'atlas_ddr_hps.cmp',generated/'atlas_ddr_hps.cmp')
        shutil.copytree(synth,generated/'synthesis')
        qip=generated/'synthesis/atlas_ddr_hps.qip'
        refs=re.findall(r'\[file join \$::quartus\(qip_path\) "([^"]+)"\]',qip.read_text())
        require(refs and all((qip.parent/x).resolve().is_relative_to(qsys) and (qip.parent/x).exists() for x in refs),'broken/untrusted QIP paths')
        (work/'START-HIER.txt').write_text('''ATLAS-16 FULL HACK+ — NUR KOMPILIERUNG UND TIMING\n\nDieser erste Vollsystem-Build ist bewusst VIDEO-ONLY. Die AV-PLL\nund GPIO0-Legacy-Audio sind deaktiviert. Externes XSD ist nicht\nnotwendig und bleibt ausgebaut. Keine externe GPIO-Verkabelung.\n\nDas Paket enthält das tatsächliche bereits erzeugte Qsys-System\nund die Atlas-CPU, Speichercontroller und Peripherien. Es ist NICHT\nder eigenständige DDR3-RAM-Scanner. Erst standalone DDR3-Test,\ndann Veröffentlichung eines vollständigen Hardware-Testplans.\n\nNur Fit/Timing: quartus_sh --flow compile atlas_hps_full_fit\nDanach output_files_HPS_FULL als ZIP schicken. Kein SOF laden,\nkeinen FPGA programmieren oder Flash schreiben. Kein HPS-MMIO.\nDie tatsächliche Allocation, Synchronizer und vollständige STA\nmüssen vor jeder Hardware-Freigabe überprüft werden.\n''')
        if a.wide:
            (work/'START-HIER.txt').write_text((HW/'hps_ddr_board/START-WIDE-FIT.txt').read_text())
            (work/'pll').mkdir()
            (work/'pll/PLL-GENERIEREN.txt').write_text(
                'Generate the actual Cyclone V atlas_pixel_pll IP here. No simulation fixture is packaged.\n'
                'Required QIP path: pll/atlas_pixel_pll.qip (relative to project root). See START-HIER.txt.\n')
        if a.native:
            (work/'START-HIER.txt').write_text((HW/'hps_ddr_board/START-NATIVE-FIT.txt').read_text())
            (work/'pll').mkdir()
            (work/'pll/PLL-GENERIEREN.txt').write_text(
                'Use actual generated Quartus FPGA PLL IP only. Required paths:\n'
                'pll/atlas_text_pixel_pll.qip and pll/atlas_audio_pll.qip. See START-HIER.txt.\n')
            shutil.copyfile(HW/'experimental/atlas_native12x21.hex',work/'atlas_native12x21.hex')
            font=work/'FONT-QUELLE';font.mkdir()
            for n in ('Liberation-OFL.txt','README.md','liberation-mono-2.1.5-bold.ttf'):
                shutil.copyfile(ROOT/'Software/fonts'/n,font/n)
            shutil.copyfile(ROOT/'Tools/build_atlas_native_font.py',font/'build_atlas_native_font.py')
        # Elaborate the *packaged* HDL set, not a broader working tree
        # that could accidentally hide a missing source. This test uses
        # only the actual generated interface declaration as a stub.
        from test_hps_ddr_board import declarations
        ports=declarations(v.read_text(),'atlas_ddr_hps')
        stub=Path(d)/'qsys_stub.v'
        stub.write_text('module atlas_ddr_hps(\n'+',\n'.join(f'{direction} wire '+(f'[{width-1}:0] ' if width>1 else '')+name for name,(direction,width) in ports.items())+'\n); endmodule\n')
        tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
        fixture=([str(HW/'sim/atlas_text_pixel_pll_fixture.sv'),str(HW/'sim/atlas_audio_pll_fixture.sv')] if a.native else [str(HW/'sim/atlas_pixel_pll_fixture.sv')] if a.wide else [])
        profile=(['-Patlas_hps_ddr_board_top.NATIVE_720P=1','-Patlas_hps_ddr_board_top.ENABLE_HDMI_AUDIO=1'] if a.native else ['-Patlas_hps_ddr_board_top.WIDE_720=1'] if a.wide else [])
        result=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(rtl),'-DATLAS_BEHAVIORAL_XSD_PHY','-s','atlas_hps_ddr_board_top','-o',str(Path(d)/'package.vvp'),str(stub),*profile,*fixture,*map(str,sorted(rtl.glob('*.sv')))],text=True,capture_output=True)
        require(result.returncode==0,result.stderr)
        require(not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',result.stderr),'packaged source port mismatch')
        print('PASS exact packaged RTL source set elaboration; NOT Quartus fitting')
        if a.wide or a.native:
            require(not any('fixture' in str(x) for x in work.rglob('*')),'simulation fixture leaked into wide package')
            require(not any(x.suffix in ('.sof','.rbf') for x in work.rglob('*')),'programming file leaked into fit-only package')
        files={str(f.relative_to(work)):hashlib.sha256(f.read_bytes()).hexdigest() for f in work.rglob('*') if f.is_file()}
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(work.rglob('*')):
                if f.is_file():z.write(f,f.relative_to(work.parent))
        with zipfile.ZipFile(out) as z:
            require(z.testzip() is None,'damaged portable package')
            for n,h in files.items():require(hashlib.sha256(z.read(package_name+'/'+n)).hexdigest()==h,'package readback mismatch '+n)
    print('PASS private portable full-system fit-only package',out.name,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':main()
