#!/usr/bin/env python3
"""Report exact fitted R9 source-level Classic gate; no physical I/O."""
import argparse,hashlib,json,re,tarfile,zipfile
from pathlib import Path
from atlas_r9_gp_binding import TOP
R8_SHA='d5058df661c15362d35b61c61390988de0cb6791a8a1d1bb2da674398c445c81'
FIT_SHA='418582c877bdd360b919e1c64298d391313d161f4abae9dd64754fdd34943eb7'
def sha(b):return hashlib.sha256(b).hexdigest()
def read_exact(p,h):
    assert p.is_file() and not p.is_symlink() and sha(p.read_bytes())==h,p
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('r8',type=Path);p.add_argument('binding',type=Path);p.add_argument('fit',type=Path);a=p.parse_args()
    read_exact(a.r8,R8_SHA);read_exact(a.fit,FIT_SHA)
    with tarfile.open(a.fit) as t:
        check=t.extractfile('seed5-source-after-fit.log').read().decode()
        for name in ('rtl/atlas16_top.sv','rtl/hack_cpu.sv','rtl/atlas_720_classic_scanout.sv',TOP):
            assert check.splitlines().count(name+': OK')==1,name
        manifest=json.load(t.extractfile('R9-BINDING.json'))
    with zipfile.ZipFile(a.binding) as z:
        assert json.loads(z.read('R9-BINDING.json'))==manifest
        top=z.read(TOP);assert sha(top)==manifest['outputs'][TOP]
    with zipfile.ZipFile(a.r8) as z:
        parent='Atlas16-Document45-HID-Fit-R8-Seed3/rtl/'
        core=z.read(parent+'atlas16_top.sv').decode();cpu=z.read(parent+'hack_cpu.sv');scan=z.read(parent+'atlas_720_classic_scanout.sv')
    assert b'.INSTRUCTION_OVERLAY(1)' in top and b'.TYPED_HID(1)' in top and b'.NATIVE_720P(NATIVE_720P)' in top
    assert b'NATIVE_720P=1' in top and '.wr_en       (hps_rom_wr_en && !INSTRUCTION_OVERLAY)' in core
    assert re.search(r'assign OVERLAY_CPU_BLOCKED=store_blocked\|\|external_cpu_reset\|\|\s*!hack_plus\|\|!FIXTURE_VALID\|\|OVERLAY_TRAP;',core)
    assert re.search(r'assign cpu_rst_combined\s*=.*?\(INSTRUCTION_OVERLAY \? OVERLAY_CPU_BLOCKED : hps_rom_wr_en\);',core,re.S)
    assert 'atlas_720_classic_scanout classic_path(' in core and '.cpu_reset(cpu_rst_combined||ext_rst)' in core
    root=Path(__file__).resolve().parents[1]
    assert cpu==(root/'Hardware/hack_cpu.sv').read_bytes() and scan==(root/'Hardware/experimental/atlas_720_classic_scanout.sv').read_bytes()
    print(json.dumps({'fitted_r9_top_sha256':sha(top),'unchanged_r8_core_sha256':sha(core.encode()),
         'hack_cpu_sha256':sha(cpu),'classic_scanout_sha256':sha(scan),
         'classic_core_present':True,'classic_scanout_present':True,
         'legacy_rom_writes_disconnected_in_overlay':True,'classic_mode_forces_cpu_reset':True,
         'typed_hid_reset_in_classic':True,'legacy_runnable_in_r9':False,
         'scope':'source-level fitted diagnostic configuration, not physical mode test'},indent=2,sort_keys=True))
if __name__=='__main__':main()
