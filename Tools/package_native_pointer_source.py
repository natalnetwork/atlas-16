#!/usr/bin/env python3
"""Private portable native pointer source-fit ZIP; no generated vendor IP."""
from pathlib import Path
import argparse,hashlib,shutil,subprocess,sys,tempfile,re,zipfile
from prepare_hps_ddr import derive
from verify_hps_ddr_generated import review
from verify_extended_hps import require
from generate_hps_full_board_project import render_pointer_qsf,render_pointer_sdc,POINTER_QPF,source_paths
from test_hps_ddr_board import declarations
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/'Hardware'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('reviewed_legacy_qsys_root',type=Path);p.add_argument('output_zip',type=Path);a=p.parse_args()
    root=a.reviewed_legacy_qsys_root.resolve(strict=True)
    v=root/'atlas_ddr_hps/synthesis/atlas_ddr_hps.v'
    result=review(root/'atlas_ddr_hps.sopcinfo',v)
    require(not result['physical_access_allowed'] and result['mailbox_abi']=='1.0','reference ports must be reviewed legacy metadata')
    ports=declarations(v.read_text(),'atlas_ddr_hps')
    require(len(ports)==99,'wrong reference port count')
    out=a.output_zip.absolute();require(not out.exists(),'refusing to overwrite package')
    name='Atlas-16-HPS-Native-Pointer-Fit'
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);work=d/name;rtl=work/'rtl';rtl.mkdir(parents=True)
        derive(work/'qsys',True)
        (work/'atlas_hps_native_pointer_fit.qsf').write_text(render_pointer_qsf())
        (work/'atlas_hps_native_pointer_fit.sdc').write_text(render_pointer_sdc())
        (work/'atlas_hps_native_pointer_fit.qpf').write_text(POINTER_QPF)
        for n,source in source_paths(native=True).items():shutil.copyfile(source,rtl/n)
        shutil.copyfile(HW/'experimental/atlas_native12x21.hex',work/'atlas_native12x21.hex')
        for source,dest in [('START-NATIVE-POINTER-FIT.txt','START-HIER.txt'),('BUILD-NATIVE-POINTER-FIT.sh','BUILD-NATIVE-POINTER-FIT.sh')]:
            shutil.copyfile(HW/'hps_ddr_board'/source,work/dest)
        (work/'pll').mkdir();(work/'pll/GENUINE-PLL-REQUIRED.txt').write_text('Copy the complete genuine Quartus pixel + audio PLL directory; see START-HIER.txt.\n')
        (work/'Tools').mkdir();(work/'Spec').mkdir()
        for n in ('verify_extended_hps.py','verify_hps_ddr_generated.py','review_pointer_qsys_files.py'):shutil.copyfile(ROOT/'Tools'/n,work/'Tools'/n)
        shutil.copyfile(ROOT/'Spec/hps_extended_aperture.json',work/'Spec/hps_extended_aperture.json')
        (work/'FONT-QUELLE').mkdir()
        for n in ('Liberation-OFL.txt','README.md','liberation-mono-2.1.5-bold.ttf'):shutil.copyfile(ROOT/'Software/fonts'/n,work/'FONT-QUELLE'/n)
        # Exact packaged core source set + stub made from previously reviewed actual
        # 99-port interface; Qsys generation/PLL/Fitter itself is NOT exercised.
        stub=d/'qsys_stub.v';stub.write_text('module atlas_ddr_hps(\n'+',\n'.join(f'{direction} wire '+(f'[{width-1}:0] ' if width>1 else '')+n for n,(direction,width) in ports.items())+'\n); endmodule\n')
        tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl'
        profile=[f'-Patlas_hps_ddr_board_top.{n}=1' for n in ('NATIVE_720P','ENABLE_HDMI_AUDIO','NATIVE_POINTER','NATIVE_CURSOR')]
        fixtures=[str(HW/'sim'/n) for n in ('atlas_text_pixel_pll_fixture.sv','atlas_audio_pll_fixture.sv')]
        check=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-I',str(rtl),'-DATLAS_BEHAVIORAL_XSD_PHY','-s','atlas_hps_ddr_board_top','-o',str(d/'package.vvp'),str(stub),*profile,*fixtures,*map(str,sorted(rtl.glob('*.sv')))],capture_output=True,text=True)
        require(check.returncode==0 and not re.search(r'Port \d+ .*expects|not a port|Padding|Pruning',check.stderr),check.stderr)
        subprocess.run(['bash','-n',str(work/'BUILD-NATIVE-POINTER-FIT.sh')],check=True)
        require(not any(f.suffix in ('.sof','.rbf','.qip','.sopcinfo') or 'fixture' in f.name for f in work.rglob('*')),'generated or fixture file leaked')
        files={str(f.relative_to(work)):hashlib.sha256(f.read_bytes()).hexdigest() for f in work.rglob('*') if f.is_file()}
        with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
            for f in sorted(work.rglob('*')):
                if f.is_file():z.write(f,f.relative_to(work.parent))
        with zipfile.ZipFile(out) as z:
            require(z.testzip() is None,'corrupt ZIP')
            for n,h in files.items():require(hashlib.sha256(z.read(name+'/'+n)).hexdigest()==h,'readback mismatch '+n)
    print('PASS pointer source-fit ZIP, exact 99-pin-interface stub elaboration, no generated vendor binaries/IP',len(files),'files',out.stat().st_size,'bytes',hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':main()
