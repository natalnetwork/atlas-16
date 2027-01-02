#!/usr/bin/env python3
"""Stage read-only ETR plus CPU1 witness; link no LW effect caller."""
import argparse,hashlib,json,os,shutil,tempfile
from pathlib import Path
from stage_atlas_r10_kernel import OBS,RESET,D
ROOT=Path(__file__).resolve().parents[1]
PINS={OBS:'5dbc52a918a3419df6d1b0a433dce59cd5dcd32d3441ece941371fe89a812620',
 RESET:'08be304673a4edb1df3abf98c6f38192776213496e7452703f3b3c543e4b8bf7',
 D+'Makefile':'321b1ab8233c8fa499cf3db871721789c9403864ae9eb3b9f9f4ff85226e4bd7',
 D+'Kconfig':'e5107787b0f5c52d39449abce65e475d681524c491a88f9e17f6b1e697b7c7f5'}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def replace(s,old,new):
 require(s.count(old)==1,'ambiguous anchor');return s.replace(old,new,1)
def plan(src):
 for n,h in PINS.items():require(sha((src/n).read_bytes())==h,'source drift '+n)
 m=json.loads((src/'atlas16-r11-reset-observer-manifest.json').read_text())
 require(m['observer_sha256']==PINS[OBS] and m['physical_access_allowed'] is False and m['lw_effect_caller_present'] is False,'wrong R11 parent')
 files={}
 r=(src/RESET).read_text()
 r=replace(r,'#endif\n\nstatic int a10_reset_init','''int atlas_r11_debug_reset_readback(u32 out[2])
{
	struct reset_simple_data *d = atlas_r10_reset_data;
	unsigned long flags;
	if (!out || !d || atlas_r10_reset_matches != 1)
		return -ENODEV;
	spin_lock_irqsave(&d->lock, flags);
	out[0] = readl(d->membase);
	out[1] = readl(d->membase + 16);
	spin_unlock_irqrestore(&d->lock, flags);
	return 0;
}
#endif

static int a10_reset_init''')
 files[RESET]=r.encode()
 s=(src/OBS).read_text()
 s=replace(s,'extern int atlas_r10_reset_readback(u32 out[5]);','extern int atlas_r10_reset_readback(u32 out[5]);\nextern int atlas_r11_etr_observe(struct atlas_bridge_owner *,const char *);')
 for phase in ('before-config','after-config'):
  s=replace(s,'if(!rc)rc=r11_reset_check("'+phase+'");','if(!rc)rc=r11_reset_check("'+phase+'");\n if(!rc)rc=atlas_r11_etr_observe(&owner,"'+phase+'");')
 files[OBS]=s.encode()
 files[D+'Makefile']=(src/(D+'Makefile')).read_bytes()+b'\n# R11 isolated read-only ETR observation\natlas16_hps_transport-$(CONFIG_ATLAS16_R10_RESET_OBSERVER) += atlas_r11_etr_idle.o atlas_r11_etr_kernel.o\n'
 for n in ('atlas_r11_etr_idle.c','atlas_r11_etr_idle.h','atlas_r11_etr_kernel.c'):
  files[D+n]=(ROOT/'Software/driver/experimental'/n).read_bytes()
 rec={'profile':'R11-CPU1-ETR-PREFLIGHT','base_pins':PINS,'outputs':{n:sha(b) for n,b in files.items()},
      'physical_access_allowed':False,'lw_effect_caller_present':False,'alternate_master_proven':False}
 return files,rec
def stage(src,dst):
 require(not dst.exists() and not dst.is_symlink(),'new clone required')
 files,rec=plan(src)
 shutil.copytree(src,dst,symlinks=True,copy_function=os.link)
 for n,b in files.items():
  p=dst/n;fd,tmp=tempfile.mkstemp(dir=p.parent)
  with os.fdopen(fd,'wb') as f:f.write(b)
  os.chmod(tmp,(p.stat().st_mode & 0o777) if p.exists() else 0o644);os.replace(tmp,p)
  if (src/n).exists():require(not os.path.samefile(src/n,p),'patched source inode shared')
 (dst/'atlas16-r11-etr-manifest.json').write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
 return rec
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('dst',type=Path)
 a=p.parse_args();print(json.dumps(stage(*vars(a).values()),indent=2,sort_keys=True))
