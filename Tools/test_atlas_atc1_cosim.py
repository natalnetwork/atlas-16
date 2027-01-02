#!/usr/bin/env python3
"""Connect actual C host to actual ATC1/ROM/Hack RTL using bounded test pipes."""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_atc1_loader import golden
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
 p.add_argument('--shared',action='store_true');p.add_argument('--board',action='store_true');a=p.parse_args();tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);payload=d/'classic.bin';raw=golden();payload.write_bytes(raw)
  rom=d/'classic.hex';rom.write_text(''.join(f'{w:04x}\n' for w, in struct.iter_unpack('<H',raw)))
  sim=d/'sim.vvp';host=d/'host'
  compile_cmd=[str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_atc1_host_cosim','-o',str(sim),*(['-Ptb_atlas_atc1_host_cosim.SHARED='+str(2 if a.board else 1)] if a.shared or a.board else []),
    *(str(hw/n) for n in ('atlas_classic_transport.sv','experimental/tb_atlas_atc1_host_cosim.sv',
        'atlas_overlay_transport.sv','atlas_sha256_block.sv','atlas_instruction_overlay.sv','hack_cpu.sv')),
    *([str(hw/'atlas_mode_bound_overlay_transport.sv')] if a.shared or a.board else []),
    *([str(hw/n) for n in ('atlas_mode_bound_board_services.sv','atlas_file_board_authority.sv','atlas_overlay_register_bridge_v2.sv')] if a.board else [])]
  subprocess.run(compile_cmd,check=True,capture_output=True,text=True,timeout=60)
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic',
    '-fsanitize=undefined','-fno-sanitize-recover=all',str(ROOT/'Tools/test_atlas_atc1_cosim.c'),
    str(ROOT/'Software/tools/atlas_atc1_loader.c'),'-lcrypto','-o',str(host)],check=True)
  for fault in range(5 if a.shared or a.board else 4):
   r=subprocess.run([str(host),str(tool/'bin/vvp'),str(lib),str(sim),str(rom),str(payload),str(fault)],
       capture_output=True,text=True,timeout=180)
   assert r.returncode==0,(fault,r.returncode,r.stdout,r.stderr)
   print(r.stdout.strip(),flush=True)
  if a.board:
   # Reject a source that exposes the shared store count during the
   # half-cycle between a Classic mode-loss event and synchronous drain.
   src=hw/'atlas_mode_bound_board_services.sv';original=src.read_text()
   old=".written_words(native_session_active?written_words:17'd0)"
   assert original.count(old)==1
   mutant=d/'board_mutant.sv';mutant.write_text(original.replace(old,'.written_words(written_words)'))
   subprocess.run([str(mutant) if arg==str(src) else arg for arg in compile_cmd],check=True,capture_output=True,text=True,timeout=60)
   r=subprocess.run([str(host),str(tool/'bin/vvp'),str(lib),str(sim),str(rom),str(payload),'1'],capture_output=True,text=True,timeout=180)
   assert r.returncode!=0 and 'stale Classic store counter visible in Native' in r.stderr,(r.returncode,r.stdout,r.stderr)
   print('PASS compiling mutation rejected: stale shared-store count after mode loss',flush=True)
if __name__=='__main__':main()
