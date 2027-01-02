#!/usr/bin/env python3
"""Actual native relative ATB2 register path through shared engine; no physical access."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');a=p.parse_args()
 tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 source=hw/'atlas_mode_bound_board_services.sv'
 original=source.read_text()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);sim=d/'sim.vvp'
  def run(src,expected=None):
   subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_mode_bound_board_native','-o',str(sim),str(src),*(str(hw/n) for n in ('experimental/tb_atlas_mode_bound_board_native.sv','atlas_mode_bound_overlay_transport.sv','atlas_overlay_register_bridge_v2.sv','atlas_file_board_authority.sv','atlas_overlay_transport.sv','atlas_sha256_block.sv','atlas_instruction_overlay.sv'))],check=True,capture_output=True,text=True,timeout=60)
   r=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(sim)],capture_output=True,text=True,timeout=300)
   if expected is None:
    assert r.returncode==0 and 'PASS shared board ATB2 native' in r.stdout,(r.returncode,r.stdout,r.stderr)
    print(r.stdout.strip(),flush=True)
   else:
    assert r.returncode!=0 and expected in r.stdout,(expected,r.returncode,r.stdout,r.stderr)
    print('PASS compiling mutation rejected:',expected,flush=True)
  run(source)
  for old,new,reason in (
    ('.rst(bind_reset),.classic_mode(classic_mode),.native_lease(native_lease),.classic_lease(classic_lease)',
     '.rst(reset),.classic_mode(classic_mode),.native_lease(native_lease&&board_ready),.classic_lease(classic_lease&&board_ready)',
     'board ready cannot fabricate fresh lease'),
    ("assign overlay_readdata=classic_mode?32'd0:native_bus_data;",
     'assign overlay_readdata=native_bus_data;',
     'all native register words hidden'),
    ("assign owner_boot=classic_mode?64'd0:native_owner_boot;",
     'assign owner_boot=native_owner_boot;',
     'Classic immediately fences native authority')):
   assert original.count(old)==1,old
   modified=original.replace(old,new)
   if reason=='all native register words hidden':
    # Both independent read fences must be removed to expose native data.
    modified=modified.replace('.avs_read(overlay_read&&!classic_mode)','.avs_read(overlay_read)')
   f=d/'mutant.sv';f.write_text(modified);run(f,reason)
if __name__=='__main__':main()
