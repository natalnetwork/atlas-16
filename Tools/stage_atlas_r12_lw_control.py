#!/usr/bin/env python3
"""Source-only R12 one-shot integration, fixture challenge cannot authorize hardware."""
import argparse,hashlib,json,os,re,shutil,tempfile
from pathlib import Path
from stage_atlas_r10_kernel import D,OBS
from stage_atlas_r12_aperture import require,replace
ROOT=Path(__file__).resolve().parents[1]
PINS={
 D+'atlas_hps_lw_diag_kernel.c':'b20984c05bc576084b9bfe4b4b3798275aac385e3f7d47de220ed113e9eac196',
 D+'atlas_r11_etr_kernel.c':'1330ff632dea4397eb18e4a3b8a2b3eb0c53613b0b8c17c3d3d47f4e1ba8713d',
 D+'Kconfig':'6bd9348abe9e0719dfd7adaf2104d711f4615ecc1c3ed3c8c24a6a95ffaf277d',
 D+'Makefile':'c3ca2e998523a5975dd4cacbfa100b88ad34864f38c2f9aae42bd8d9293c022f',
 OBS:'d5d1d37a947e5fdc6ac0e264e07a24313738303057d1caa52a1c16089d24c2dc'}
PARENT='afa8eee546c8a71edf99f752b53042a2668b56d44fd56e50ea68d082e7966405'
def sha(b):return hashlib.sha256(b).hexdigest()
def plan(src,token):
 require(re.fullmatch('[A-F0-9]{16}',token) is not None and token!='0'*16,'invalid operator challenge')
 raw=(src/'atlas16-r12-aperture-walk-manifest.json').read_bytes();require(sha(raw)==PARENT,'wrong aperture-walk parent')
 for n,h in json.loads(raw)['outputs'].items():require(sha((src/n).read_bytes())==h,'parent drift '+n)
 for n,h in PINS.items():require(sha((src/n).read_bytes())==h,'source drift '+n)
 files={}
 s=(src/OBS).read_text()
 s=replace(s,'extern int atlas_r11_etr_observe(struct atlas_bridge_owner *,const char *);',
 '''extern int atlas_r11_etr_observe(struct atlas_bridge_owner *,const char *);
#ifdef CONFIG_ATLAS16_R12_LW_ONE_SHOT
extern int atlas_r12_lw_control_once(struct atlas_bridge_owner *,struct atlas_socfpga_image *,unsigned);
#define ATLAS_DIAG_MARKER "r12-lw-control-only-v1"
#else
#define ATLAS_DIAG_MARKER "r11-lw-control-only-v1"
#endif''')
 s=replace(s,'!strcmp(marker,"r11-lw-control-only-v1");','!strcmp(marker,ATLAS_DIAG_MARKER);')
 s=replace(s,'#ifdef CONFIG_ATLAS16_ISOLATED_GP_OBSERVER\n if(!rc){',
 '''#ifdef CONFIG_ATLAS16_R12_LW_ONE_SHOT
 if(!rc){
  /* No R9 fresh GP observer here: the one-shot itself owns the fresh epoch. */
  unsigned cold=scope==ATLAS_MGR_POWERUP_BITS&&atlas_manager_first_config_cold(&a,&b);
  rc=atlas_r12_lw_control_once(owner,&lease,cold);
  if(owner->lw_diag_hold||lease.lw_diag_hold){
   pr_err("Atlas16 R12 uncertain LW state; references retained; no reset/retry\\n");
   /* Preserve stack-owned lease and owner indefinitely on ambiguous effect.
      No normal release or automatic reset after a possible bridge change. */
   for(;;)schedule_timeout_uninterruptible(MAX_SCHEDULE_TIMEOUT);
  }
 }
#elif defined(CONFIG_ATLAS16_ISOLATED_GP_OBSERVER)
 if(!rc){''')
 s=replace(s,'msecs_to_jiffies(IS_ENABLED(CONFIG_ATLAS16_ISOLATED_FIRST_CONFIG)?10000:3000)',
 'msecs_to_jiffies(IS_ENABLED(CONFIG_ATLAS16_R12_LW_ONE_SHOT)?180000:IS_ENABLED(CONFIG_ATLAS16_ISOLATED_FIRST_CONFIG)?10000:3000)')
 files[OBS]=s.encode()
 name=D+'atlas_hps_lw_diag_kernel.c';s=(src/name).read_text()
 s=replace(s,'"/soc/usb@ffb00000","/soc/watchdog@ffd03000","/MiSTer_fb"','''"/soc/usb@ffb00000","/soc/watchdog@ffd03000","/MiSTer_fb"
#ifdef CONFIG_ATLAS16_R12_LW_ONE_SHOT
        ,"/cpus/cpu@1","/pmu@ff111000"
#endif''')
 s=replace(s,'!strcmp(marker,"r10-lw-control-only-v1");','''#ifdef CONFIG_ATLAS16_R12_LW_ONE_SHOT
       !strcmp(marker,"r12-lw-control-only-v1");
#else
       !strcmp(marker,"r10-lw-control-only-v1");
#endif''')
 s=replace(s,'''    if(a==ATLAS_LW_DIAG_OPEN&&scope==AB_R8_ISOLATED_BITS)return fpga_bridge_enable(c->owner->bridge[0]);
    if(a==ATLAS_LW_DIAG_CLOSE&&scope==AB_R8_LW_ONLY_BITS)return fpga_bridge_disable(c->owner->bridge[0]);''',
 '''    if(a==ATLAS_LW_DIAG_OPEN&&scope==AB_R8_ISOLATED_BITS){
        int rc=fpga_bridge_enable(c->owner->bridge[0]);
        pr_info("Atlas16 LW control effect open rc=%d; no aperture access\\n",rc);return rc;
    }
    if(a==ATLAS_LW_DIAG_CLOSE&&scope==AB_R8_LW_ONLY_BITS){
        int rc=fpga_bridge_disable(c->owner->bridge[0]);
        pr_info("Atlas16 LW control effect close rc=%d; no aperture access\\n",rc);return rc;
    }''')
 files[name]=s.encode()
 name=D+'atlas_r11_etr_kernel.c';s=(src/name).read_text()
 s=replace(s,'static int precheck(struct atlas_bridge_owner *owner,struct atlas_r11_etr_sample *s)',
 'static int precheck(struct atlas_bridge_owner *owner,struct atlas_r11_etr_sample *s,enum atlas_r8_bridge_scope expected)')
 s=replace(s,'atlas_r8_bridge_scope(rows,4,0x1ffu)!=AB_R8_ISOLATED_BITS)',
 '''atlas_r8_bridge_scope(rows,4,0x1ffu)!=expected||
       (expected!=AB_R8_ISOLATED_BITS&&expected!=AB_R8_LW_ONLY_BITS)||
       (expected==AB_R8_LW_ONLY_BITS&&!owner->lw_diag_hold))''')
 s=replace(s,'static int sample(struct atlas_bridge_owner *owner,void __iomem *base,struct atlas_r11_etr_sample *s)',
 'static int sample(struct atlas_bridge_owner *owner,void __iomem *base,struct atlas_r11_etr_sample *s,enum atlas_r8_bridge_scope expected)')
 s=replace(s,'precheck(owner,s)','precheck(owner,s,expected)');s=replace(s,'precheck(owner,&final)','precheck(owner,&final,expected)')
 s=replace(s,'int atlas_r11_etr_observe(struct atlas_bridge_owner *owner,const char *phase)',
 'static int etr_observe_scope(struct atlas_bridge_owner *owner,const char *phase,enum atlas_r8_bridge_scope expected)')
 s=replace(s,'precheck(owner,&a)','precheck(owner,&a,expected)')
 s=replace(s,'sample(owner,base,&a)','sample(owner,base,&a,expected)');s=replace(s,'sample(owner,base,&b)','sample(owner,base,&b,expected)')
 s+='''\nint atlas_r11_etr_observe(struct atlas_bridge_owner *owner,const char *phase)
{return etr_observe_scope(owner,phase,AB_R8_ISOLATED_BITS);}
#ifdef CONFIG_ATLAS16_R12_LW_ONE_SHOT
int atlas_r12_etr_observe_scope(struct atlas_bridge_owner *owner,enum atlas_r8_bridge_scope expected)
{return etr_observe_scope(owner,"one-shot",expected);}
#endif
'''
 files[name]=s.encode()
 files[D+'Kconfig']=(src/(D+'Kconfig')).read_bytes()+b'''
config ATLAS16_R12_LW_ONE_SHOT
	bool "Atlas16 R12 supervised one-shot LW control experiment"
	depends on ATLAS16_R12_APERTURE_GUARD && ATLAS16_R10_LW_CONTROL_DIAG
	default n
	help
	  Requires separately reviewed per-boot operator challenge and handoff.
	  Never admits a guest or accesses a fabric aperture.
'''
 files[D+'Makefile']=(src/(D+'Makefile')).read_bytes()+b'\natlas16_hps_transport-$(CONFIG_ATLAS16_R12_LW_ONE_SHOT) += atlas_r12_lw_control_kernel.o atlas_r12_lw_authority.o atlas_r12_boot_receipt.o\n'
 for n in ('atlas_r12_lw_control_kernel.c','atlas_r12_lw_authority.c','atlas_r12_lw_authority.h','atlas_r12_boot_receipt.c','atlas_r12_boot_receipt.h'):
  files[D+n]=(ROOT/'Software/driver/experimental'/n).read_bytes()
 files[D+'atlas_r12_test_token.h']=('#define ATLAS_R12_TEST_TOKEN "'+token+'"\n').encode()
 return files,{'profile':'R12-LW-CONTROL-SOURCE-ONLY','parent_manifest_sha256':PARENT,
  'base_pins':PINS,'outputs':{n:sha(b) for n,b in files.items()},
  'physical_access_allowed':False,'source_only':True,'operator_setup_qualified':False}
def stage(src,dst,token):
 require(not dst.exists() and not dst.is_symlink(),'fresh source required')
 files,r=plan(src,token)
 shutil.copytree(src,dst,copy_function=os.link,symlinks=True)
 for n,b in files.items():
  p=dst/n;fd,tmp=tempfile.mkstemp(dir=p.parent)
  with os.fdopen(fd,'wb') as f:f.write(b)
  os.chmod(tmp,(p.stat().st_mode&0o777) if p.exists() else 0o644);os.replace(tmp,p)
  if (src/n).exists():require(not os.path.samefile(src/n,p),'shared patched inode')
 (dst/'atlas16-r12-lw-control-manifest.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('dst',type=Path);p.add_argument('--fixture-token',required=True)
 a=p.parse_args();print(json.dumps(stage(a.parent,a.dst,a.fixture_token),indent=2,sort_keys=True))
