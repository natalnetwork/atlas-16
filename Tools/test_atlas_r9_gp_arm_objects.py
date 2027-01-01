#!/usr/bin/env python3
"""Inspect actual target ARM objects, never execute them on devices."""
import json,re,subprocess,sys
from pathlib import Path
from prepare_atlas_protected_kernel import verify_config

def symbols(p):
 h=subprocess.check_output(['readelf','-h',str(p)],text=True);assert 'ELF32' in h and re.search(r'Machine:\s+ARM',h),p
 return {l.split()[-1] for l in subprocess.check_output(['readelf','-Ws',str(p)],text=True).splitlines() if len(l.split())>=8}
def examine(target,policy,kernel):
 for p in (target,policy,kernel):assert p.is_file() and not p.is_symlink();symbols(p)
 def dis(n):return subprocess.check_output(['arm-linux-gnueabihf-objdump','-d','--disassemble='+n,str(target)],text=True)
 assert re.search(r'\bldr\s+\w+, \[\w+, #20\]',dis('atlas_target_gp_read_gpi'))
 assert re.search(r'\bldr\s+\w+, \[\w+, #16\]',dis('atlas_target_gp_read_gpo'))
 w=dis('atlas_target_gp_write_gpo');assert len(re.findall(r'\bstr\s+\w+, \[\w+, #16\]',w))==1 and not re.search(r'\bstr\s+\w+, \[\w+, #20\]',w)
 k=symbols(kernel);assert {'atlas_gp_kernel_observe','atlas_gp_observe','atlas_socfpga_witness','atlas_bridge_owner_snapshot','atlas_target_gp_read_gpi','atlas_target_gp_read_gpo','atlas_target_gp_write_gpo'}<=k
 assert not k&{'fpga_bridge_enable','fpga_bridge_disable','ioremap','readl','writel','atlas_kio_chrdev_register','atlas_bridge_owner_step_r8'}
 assert 'atlas_gp_observe' in symbols(policy)
if __name__=='__main__':
 target,policy,kernel=map(Path,sys.argv[1:4]);examine(target,policy,kernel)
 if len(sys.argv)==7:
  observer,cfg,manifest=map(Path,sys.argv[4:7]);m=json.loads(manifest.read_text())['gp_observer'];verify_config(cfg.read_text(),True,True,True,True,True);assert 'atlas_gp_kernel_observe' in symbols(observer) and observer.read_bytes().count(bytes.fromhex(m['rbf_sha256']))==1
 print('PASS ARM GP reads hard offsets 0x10/0x14, exactly one GPO store, no bridge/window/provider calls')
