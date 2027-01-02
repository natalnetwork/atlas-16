#!/usr/bin/env python3
"""Connect actual C host to actual ATC1/ROM/Hack RTL using bounded test pipes."""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_atc1_loader import golden
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr')
 a=p.parse_args();tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);payload=d/'classic.bin';raw=golden();payload.write_bytes(raw)
  rom=d/'classic.hex';rom.write_text(''.join(f'{w:04x}\n' for w, in struct.iter_unpack('<H',raw)))
  sim=d/'sim.vvp';host=d/'host'
  subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_atc1_host_cosim','-o',str(sim),
    *(str(hw/n) for n in ('atlas_classic_transport.sv','experimental/tb_atlas_atc1_host_cosim.sv',
        'atlas_overlay_transport.sv','atlas_sha256_block.sv','atlas_instruction_overlay.sv','hack_cpu.sv'))],
    check=True,capture_output=True,text=True,timeout=60)
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic',
    '-fsanitize=undefined','-fno-sanitize-recover=all',str(ROOT/'Tools/test_atlas_atc1_cosim.c'),
    str(ROOT/'Software/tools/atlas_atc1_loader.c'),'-lcrypto','-o',str(host)],check=True)
  for fault in range(4):
   r=subprocess.run([str(host),str(tool/'bin/vvp'),str(lib),str(sim),str(rom),str(payload),str(fault)],
       capture_output=True,text=True,timeout=180)
   assert r.returncode==0,(fault,r.returncode,r.stdout,r.stderr)
   print(r.stdout.strip(),flush=True)
if __name__=='__main__':main()
