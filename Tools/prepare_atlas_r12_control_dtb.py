#!/usr/bin/env python3
"""R12 fixture DTB: empty reserved per-boot receipt, no authority."""
import argparse,hashlib,json,subprocess
from pathlib import Path
from prepare_atlas_protected_dtb import fdt_tree,string
from prepare_atlas_r10_lw_dtb import TOOL_PINS,memreserve
from prepare_atlas_r11_no_aperture import audit as r11_audit
PIN='9e88c658767bf8c6e831c3425ec8fcd0d3ccb9a2f5af8389b7c34b5ce425c2f8'
MARK='r12-lw-control-only-v1';PROP='atlas16,r12-boot-receipt'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def plan(base):
 require(base['/chosen']['atlas16,lw-control-diagnostic']==string('r11-lw-control-only-v1') and PROP not in base['/chosen'],'wrong R11 parent')
 new={k:dict(v) for k,v in base.items()}
 new['/chosen']['atlas16,lw-control-diagnostic']=string(MARK);new['/chosen'][PROP]=bytes(32)
 return new
def audit(t):
 out=r11_audit(t)
 require(t['/chosen']['atlas16,lw-control-diagnostic']==string(MARK),'wrong R12 marker')
 require(t['/chosen'][PROP]==bytes(32),'nonempty or malformed boot receipt')
 out.update(profile='R12-LW-CONTROL-FIXTURE',receipt_preallocated=True,operator_setup_qualified=False,physical_access_allowed=False)
 return out
def stage(parent,out,get,put):
 require(sha(parent.read_bytes())==PIN,'exact R11 parent DTB')
 for n,p in [('fdtget',get),('fdtput',put)]:require(sha(p.read_bytes())==TOOL_PINS[n],'wrong FDT tool')
 require(not out.exists() and not out.is_symlink(),'new output required')
 old=parent.read_bytes();new=plan(fdt_tree(parent,str(get)));r=audit(new)
 with out.open('xb') as f:f.write(old)
 subprocess.run([str(put),'-t','s',str(out),'/chosen','atlas16,lw-control-diagnostic',MARK],check=True)
 subprocess.run([str(put),'-t','bx',str(out),'/chosen',PROP]+['0']*32,check=True)
 require(fdt_tree(out,str(get))==new and memreserve(out.read_bytes())==memreserve(old),'unexpected DTB delta')
 r.update(candidate_sha256=sha(out.read_bytes()),parent_sha256=PIN)
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('parent','out','get','put'):p.add_argument(n,type=Path)
 a=p.parse_args();print(json.dumps(stage(*vars(a).values()),sort_keys=True,indent=2))
