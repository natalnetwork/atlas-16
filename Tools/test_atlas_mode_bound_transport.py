#!/usr/bin/env python3
"""Shared native/Classic single-engine RTL fixture, no HPS aperture."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');a=p.parse_args()
 tool=a.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware'
 data=struct.pack('<90112H',*((i*73^(8*0x1245)^(i>>3))&65535 for i in range(90112)))
 assert hashlib.sha256(data).hexdigest()=='ceea12ac28008d5f76e9d0eca2e82b25020157955ad1663c99d50285c70fa931'
 src=hw/'atlas_mode_bound_overlay_transport.sv'
 original=src.read_text();assert original.count('atlas_overlay_transport #(')==1
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);sim=d/'sim.vvp'
  def run(source,expected=None):
   subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_mode_bound_transport','-o',str(sim),str(source),
    *(str(hw/n) for n in ('experimental/tb_atlas_mode_bound_transport.sv','atlas_overlay_transport.sv','atlas_sha256_block.sv','atlas_instruction_overlay.sv'))],
                  check=True,capture_output=True,text=True,timeout=60)
   r=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(sim)],capture_output=True,text=True,timeout=180)
   if expected is None:
    assert r.returncode==0 and 'PASS shared ATC mode-bound transport' in r.stdout,(r.returncode,r.stdout,r.stderr)
    print(r.stdout.strip(),flush=True)
   else:
    assert r.returncode!=0 and expected in r.stdout,(expected,r.returncode,r.stdout,r.stderr)
    print('PASS compiling mutation rejected:',expected,flush=True)
  run(src)
  for old,new,why in (
      ('if(rst)begin armed<=0;','if(rst)begin armed<=1;','cold high cannot bind'),
      ('(native_lease&&!classic_lease&&NATIVE_SHA!=0)','(native_lease&&NATIVE_SHA!=0)','simultaneous leases refused'),
      ('(pages!=8||digest!=NATIVE_SHA)','(digest!=NATIVE_SHA)','native exact reply'),
      ('(pages!=8||digest!=NATIVE_SHA)','(pages!=8)','native exact reply'),
      ('classic_mode==bound_classic&&','1\'b1&&','mode change blocks live Native'),
      ('assign classic_req_ready=active_classic&&engine_req_ready;','assign classic_req_ready=engine_req_ready;','inactive Classic output fenced'),
      ('bound_classic&&opcode==4\'d3&&word_value[15]&&word_value[15:13]!=3\'b111','1\'b0','classic exact reply')):
   n=original.count(old);assert n>=1,(old,n)
   modified=original.replace(old,new)
   if why=='simultaneous leases refused':
    modified=modified.replace('!classic_mode&&native_lease&&!classic_lease&&NATIVE_SHA!=0','!classic_mode&&native_lease&&NATIVE_SHA!=0')
   f=d/'mutant.sv';f.write_text(modified);run(f,why)
if __name__=='__main__':main()
