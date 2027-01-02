#!/usr/bin/env python3
"""File-only R11 DTB restriction and enabled-address inventory.
Does not establish runtime no-aperture or alternate-master authority."""
import argparse,hashlib,json,struct,subprocess
from pathlib import Path
from prepare_atlas_protected_dtb import fdt_tree,string,BRIDGES
from prepare_atlas_r10_lw_dtb import TOOL_PINS,KEEP,memreserve
PIN='4efb9809857307f2136c5d4e9e15ca6ab2e545c6cf953cdf405454e0d47e87a2'
PMU='/pmu@ff111000';CPU1='/cpus/cpu@1'
MARKER='r11-lw-control-only-v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def expected(base):
 require(base['/chosen']['atlas16,lw-control-diagnostic']==string('r10-lw-control-only-v1'),'wrong parent marker')
 require(PMU in base and CPU1 in base and base[PMU].get('status',string('okay'))==string('okay'),'missing R10 debug nodes')
 new={k:dict(v) for k,v in base.items()}
 for n in (PMU,CPU1):new[n]['status']=string('disabled')
 new['/chosen']['atlas16,lw-control-diagnostic']=string(MARKER)
 return new
def audit(t):
 def enabled(n):
  parts=n.strip('/').split('/')
  return all(t['/'+ '/'.join(parts[:i])].get('status',string('okay'))==string('okay') for i in range(1,len(parts)+1) if '/'+ '/'.join(parts[:i]) in t)
 one=struct.pack('>I',1)
 require(t['/']['#address-cells']==one and t['/']['#size-cells']==one and t['/soc']['#address-cells']==one and t['/soc']['#size-cells']==one and t['/soc']['ranges']==b'','unsupported address translation')
 require(not enabled(PMU) and not enabled(CPU1) and enabled('/cpus/cpu@0'),'debug PMU or second CPU still enabled')
 require(not enabled('/atlas16-kio@ff240000') and not enabled('/atlas16-ddr-owner'),'provider enabled')
 require(all('bridge-enable' not in t[n] and enabled(n) for n in BRIDGES.values()),'bridge enable directive')
 ranges=[]
 for n,props in t.items():
  if not enabled(n) or 'reg' not in props:continue
  b=props['reg']
  if n=='/cpus/cpu@0':require(b==bytes(4),'CPU0 identifier');continue
  if n.startswith('/soc/clkmgr@ffd04000/clocks/'):
   # These are exact one-cell offsets in the already-mapped clock
   # manager, not translated system-bus ranges.
   require(len(b)==4 and int.from_bytes(b,'big')<0x1000,'clock register offset');continue
  require(n in KEEP or n in ('/memory','/intc@fffed000','/reserved-memory/atlas16@30000000'),'unreviewed active register node '+n)
  require(len(b)>0 and len(b)%8==0,'invalid reg extent '+n)
  for start,size in struct.iter_unpack('>II',b):
   end=start+size
   require(size>0 and end<=0x100000000,'bad address range')
   for lo,hi in ((0xc0000000,0xfc000000),(0xff000000,0xff200000),(0xff200000,0xff400000)):
    require(end<=lo or start>=hi,'active register overlaps fabric/debug aperture: '+n)
   ranges.append((n,start,size))
 return {'pmu_disabled':True,'cpu1_disabled':True,'lw_reg_overlap':0,'enabled_register_ranges':ranges,
         'runtime_no_aperture_qualified':False,'alternate_master_proven':False,'physical_access_allowed':False}
def stage(base,out,get,put):
 require(sha(base.read_bytes())==PIN,'wrong exact R10 DTB')
 for n,p in [('fdtget',get),('fdtput',put)]:require(sha(p.read_bytes())==TOOL_PINS[n],'wrong FDT tool')
 require(not out.exists() and not out.is_symlink(),'new file required')
 raw=base.read_bytes();b=fdt_tree(base,str(get));new=expected(b);r=audit(new)
 with out.open('xb') as f:f.write(raw)
 for n,prop,value in [(PMU,'status','disabled'),(CPU1,'status','disabled'),('/chosen','atlas16,lw-control-diagnostic',MARKER)]:
  subprocess.run([str(put),'-t','s',str(out),n,prop,value],check=True)
 got=fdt_tree(out,str(get));require(got==new and memreserve(out.read_bytes())==memreserve(raw),'unexpected DTB delta')
 r.update(profile=MARKER,parent_sha256=PIN,candidate_sha256=sha(out.read_bytes()),status='file-only-no-aperture-inventory')
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('base','out','get','put'):p.add_argument(n,type=Path)
 a=p.parse_args();print(json.dumps(stage(*vars(a).values()),sort_keys=True,indent=2))
