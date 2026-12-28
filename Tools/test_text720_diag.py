#!/usr/bin/env python3
"""Native board, exact HDMI raster and reproducible fit-only package."""
from pathlib import Path
import argparse,hashlib,re,subprocess,tempfile,zipfile,sys
from PIL import Image
from build_text720_diag import build
from package_text720_diag import package
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
P=HW/'text720_selftest'
def pins(s):
    return {n:ball for ball,n in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',s,re.M)}
def static_check():
    qsf=(P/'atlas_text720_diag.qsf').read_text();sdc=(P/'atlas_text720_diag.sdc').read_text()
    expected=pins((HW/'rom_selftest/atlas_rom_diag.qsf').read_text())
    expected['KEY0']=expected.pop('KEY[0]');del expected['KEY[1]'];del expected['SW[0]']
    actual=pins(qsf);assert actual==expected and len(actual)==38 and len(set(actual.values()))==38
    assert {n for n in re.findall(r'^set_instance_assignment -name IO_STANDARD "3.3-V LVTTL" -to (\S+)$',qsf,re.M)}==set(actual)
    assert '5CSEBA6U23I7' in qsf and 'TOP_LEVEL_ENTITY atlas_text720_diag_top' in qsf
    assert qsf.count('QIP_FILE pll/atlas_text_pixel_pll.qip')==1
    assert 'derive_pll_clocks' in sdc and '1000.0/74.25' in sdc and '> 0.002' in sdc
    assert '-invert [get_ports HDMI_TX_CLK]' in sdc and 'set_output_delay' in sdc
    assert not re.search(r'^\s*(set_clock_groups|set_multicycle_path)\b',sdc,re.M)
    assert len(re.findall(r'^set_false_path\b',sdc,re.M))==6
    sources=[(P/n).resolve() for n in re.findall(r'^set_global_assignment -name SYSTEMVERILOG_FILE (\S+)$',qsf,re.M)]
    assert len(sources)==9 and all(f.is_file() and 'fixture' not in f.name for f in sources)
    return sources
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
    a.add_argument('--package-only',action='store_true');a.add_argument('--capture',type=Path);args=a.parse_args()
    sources=static_check()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);a,b=d/'a.zip',d/'b.zip'
        digest,n=package(a);digest2,n2=package(b);assert digest==digest2 and n==n2 and a.read_bytes()==b.read_bytes()
        with zipfile.ZipFile(a) as z:
            p='Atlas-16-Text720-Fit/'
            assert all(i.filename.startswith(p) for i in z.infolist())
            assert not any(i.filename.endswith(('.sof','.rbf','.pof','.jic','.qip')) for i in z.infolist())
            assert len(z.read(p+'rom_test.hex').splitlines())==32768
            assert len(z.read(p+'atlas_text8x14.hex').splitlines())==4096
            assert 'native-text720.asm' in '\n'.join(z.namelist())
        print(f'PASS 38 known pin mappings, conservative SDC, {n} deterministic source-only ZIP entries SHA256 {digest}',flush=True)
        if args.package_only:return
        build(d)
        tool=args.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
        compiler=[str(tool/'bin/iverilog'),'-B',str(lib)] if tool.exists() else ['iverilog']
        simulator=[str(tool/'bin/vvp'),'-M',str(lib)] if tool.exists() else ['vvp']
        binary=d/'tb.vvp'
        subprocess.run([*compiler,'-g2012','-s','tb_atlas_text720_top','-o',str(binary),*map(str,sources),str(HW/'sim/atlas_text_pixel_pll_fixture.sv'),str(P/'tb_atlas_text720_top.sv')],check=True,cwd=d)
        subprocess.run([*simulator,str(binary)],check=True,cwd=d,timeout=600)
        im=Image.open(d/'720p-board-frame.ppm');assert im.size==(1280,720);im.load()
        if args.capture:
            p=args.capture.resolve();p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
            print('PNG SHA256',hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=='__main__':main()
