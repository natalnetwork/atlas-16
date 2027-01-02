#!/usr/bin/env python3
"""Stage an independent read-only physical page-table witness."""
import argparse,hashlib,json,os,shutil,tempfile
from pathlib import Path
from stage_atlas_r12_aperture import PINS,BASE_MANIFEST,require,replace
from stage_atlas_r10_kernel import D,OBS
ROOT=Path(__file__).resolve().parents[1]
OB='518579e799f07e2851d5aa2bc8356f75369a179e66d4ced25e05fc75ed047143'
MK='10e5e76d3e7849584ea9d136fe73d8b1509f115fb7d0b47a378aa3ace7b57a54'
def sha(b):return hashlib.sha256(b).hexdigest()
def plan(src):
 raw=(src/'atlas16-r12-aperture-manifest.json').read_bytes();m=json.loads(raw)
 require(m['profile']=='R12-APERTURE-GUARD-SOURCE' and m['parent_manifest_sha256']==BASE_MANIFEST and m['base_pins']==PINS and not m['physical_access_allowed'],'wrong map stage')
 for n,h in m['outputs'].items():require(sha((src/n).read_bytes())==h,'mapping source drift '+n)
 require(sha((src/OBS).read_bytes())==OB and sha((src/(D+'Makefile')).read_bytes())==MK,'wrong observer source')
 s=(src/OBS).read_text()
 s=replace(s,'extern int atlas_r11_etr_observe(struct atlas_bridge_owner *,const char *);','''extern int atlas_r11_etr_observe(struct atlas_bridge_owner *,const char *);
#ifdef CONFIG_ATLAS16_R12_APERTURE_GUARD
extern int atlas_r12_aperture_walk(unsigned *,unsigned *);
static int r12_aperture_check(const char *phase)
{
	unsigned sections=0,pages=0;
	int rc=atlas_r12_aperture_walk(&sections,&pages);
	pr_info("Atlas16 R12 aperture %s rc=%d sections=%u pages=%u; no fabric access\\n",
		phase,rc,sections,pages);
	return rc;
}
#endif''')
 for phase in ('before-config','after-config'):
  old='if(!rc)rc=atlas_r11_etr_observe(&owner,"'+phase+'");'
  s=replace(s,old,old+'\n#ifdef CONFIG_ATLAS16_R12_APERTURE_GUARD\n if(!rc)rc=r12_aperture_check("'+phase+'");\n#endif')
 files={OBS:s.encode(),D+'Makefile':(src/(D+'Makefile')).read_bytes()+b'\natlas16_hps_transport-$(CONFIG_ATLAS16_R12_APERTURE_GUARD) += atlas_r12_aperture_walk.o\n'}
 for n in ('atlas_r12_aperture_walk.c','atlas_r12_shortdesc.h'):
  files[D+n]=(ROOT/'Software/driver/experimental'/n).read_bytes()
 return files,{'profile':'R12-APERTURE-WALK-PREFLIGHT','parent_manifest_sha256':sha(raw),
   'outputs':{n:sha(b) for n,b in files.items()},'physical_access_allowed':False,
   'runtime_no_aperture_qualified':False,'lw_effect_caller_present':False}
def stage(src,dst):
 require(not dst.exists() and not dst.is_symlink(),'fresh clone required')
 files,r=plan(src);shutil.copytree(src,dst,symlinks=True,copy_function=os.link)
 for n,b in files.items():
  p=dst/n;fd,tmp=tempfile.mkstemp(dir=p.parent)
  with os.fdopen(fd,'wb') as f:f.write(b)
  os.chmod(tmp,(p.stat().st_mode&0o777) if p.exists() else 0o644);os.replace(tmp,p)
  if (src/n).exists():require(not os.path.samefile(src/n,p),'shared patched inode')
 (dst/'atlas16-r12-aperture-walk-manifest.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('dst',type=Path)
 a=p.parse_args();print(json.dumps(stage(*vars(a).values()),indent=2,sort_keys=True))
