#!/usr/bin/env python3
"""Resolve and audit a restrictive R11 Kconfig; no kernel build or board access."""
import argparse,hashlib,json,os,re,shutil,subprocess
from pathlib import Path
from build_atlas_r10_preflight_kernel import RBF,CPIO
PARENT='df56c375afd92e3774b107e880fddae77db9ab91eab8cfb20af55538d219cda4'
MANIFEST='8b956c78b2dee9a88bac7f5c5bd24aa902689370cf68d404de9ae41f766db408'
CONFIG_SCRIPT='f2f312526fdb71824d0b52aa82879fec2699b7d38cdd41d74c3c3e451e4bc669'
COMPILER='c502a6d1d3e6105b02d1737dca36d4194984934fef5a19d298e1e06aee5da5a8'
REQUEST_OFF=('SMP','PERF_EVENTS','ARM_PMU','FTRACE','UPROBES','DEBUG_USER','CPU_FREQ','CPU_IDLE','DEBUG_INFO')
FORBIDDEN=REQUEST_OFF+('SMP_ON_UP','HW_PERF_EVENTS','HAVE_HW_BREAKPOINT','UPROBE_EVENTS',
 'KPROBES','KPROBE_EVENTS','DEVMEM','DEVKMEM','UIO','MODULES','OF_OVERLAY','FPGA_REGION',
 'KEXEC','DEBUG_FS','BPF_SYSCALL','CORESIGHT','KGDB','PROC_KCORE',
 'TRACING','EVENT_TRACING','DYNAMIC_FTRACE','FUNCTION_TRACER')
REQUIRED=('ARM','ARCH_INTEL_SOCFPGA','RESET_SOCFPGA','FPGA_MGR_SOCFPGA',
 'SERIAL_8250_CONSOLE','FW_LOADER','BLK_DEV_INITRD','ATLAS16_R10_RESET_OBSERVER',
 'ATLAS16_R10_LW_CONTROL_DIAG','ATLAS16_ISOLATED_GP_OBSERVER','ATLAS16_ISOLATED_FIRST_CONFIG')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def parse(s):
 result={}
 for ln in s.splitlines():
  m=re.fullmatch(r'CONFIG_([A-Z0-9_]+)=(.+)',ln)
  z=re.fullmatch(r'# CONFIG_([A-Z0-9_]+) is not set',ln)
  if m or z:
   k,v=m.groups() if m else (z.group(1),'n')
   require(k not in result,'duplicate config '+k);result[k]=v
 return result
def audit(s):
 cfg=parse(s)
 for k in REQUIRED:require(cfg.get(k)=='y','required config '+k)
 for k in FORBIDDEN:require(cfg.get(k,'n')=='n','forbidden config '+k)
 require(cfg.get('EXTRA_FIRMWARE')=='"atlas16-r9-gp.rbf"','firmware drift')
 require(cfg.get('INITRAMFS_SOURCE')=='"isolated-rootfs/atlas-isolated.cpio"','initramfs drift')
 return cfg
def prepare(src,old,cross,out):
 src,old,cross,out=map(Path.resolve,(src,old,cross,out))
 require(not out.exists() and not out.is_symlink(),'new output directory required')
 require(sha(old/'.config')==PARENT,'wrong exact R10 config')
 require(sha(src/'atlas16-r10-preflight-manifest.json')==MANIFEST,'wrong R10 source manifest')
 require(sha(src/'scripts/config')==CONFIG_SCRIPT,'config editor drift')
 m=json.loads((src/'atlas16-r10-preflight-manifest.json').read_text())
 for name,h in m['outputs'].items():require(sha(src/name)==h,'source drift '+name)
 require(sha(old/'pinned-firmware/atlas16-r9-gp.rbf')==RBF,'firmware drift')
 require(sha(old/'isolated-rootfs/atlas-isolated.cpio')==CPIO,'initramfs drift')
 compiler=cross/'usr/bin/arm-linux-gnueabihf-gcc-14'
 require(sha(compiler)==COMPILER,'compiler drift')
 host=old.parent/'hosttools/usr'
 env=dict(os.environ,PATH=str(cross/'usr/bin')+':'+str(host/'bin')+':'+os.environ['PATH'],
    LD_LIBRARY_PATH=str(cross/'usr/lib/x86_64-linux-gnu')+':'+str(host/'lib/x86_64-linux-gnu'),
    BISON_PKGDATADIR=str(host/'share/bison'),M4=str(host/'bin/m4'))
 out.mkdir();shutil.copyfile(old/'.config',out/'.config')
 args=[str(src/'scripts/config'),'--file',str(out/'.config')]
 for k in REQUEST_OFF:args+=['--disable',k]
 subprocess.run(args,check=True)
 mk=['make','-C',str(src),'O='+str(out),'ARCH=arm','CROSS_COMPILE='+str(cross/'usr/bin/arm-linux-gnueabihf-'),
    'CC='+str(compiler)+' -mfloat-abi=soft','HOSTCC=gcc','LOCALVERSION=','olddefconfig']
 subprocess.run(mk,env=env,check=True,stdout=subprocess.DEVNULL)
 actual=audit((out/'.config').read_text())
 previous=parse((old/'.config').read_text())
 changes={k:[previous.get(k),actual.get(k)] for k in sorted(set(previous)|set(actual)) if previous.get(k)!=actual.get(k)}
 rec={'profile':'R11-KCONFIG-REVIEW','parent_config_sha256':PARENT,
      'resolved_sha256':sha(out/'.config'),'source_manifest_sha256':MANIFEST,
      'changes':changes,'runtime_no_aperture_qualified':False,'alternate_master_proven':False,
      'physical_access_allowed':False,'kernel_linked':False}
 (out/'r11-kconfig-review.json').write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
 return rec
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','parent','cross','out'):p.add_argument(n,type=Path)
 a=p.parse_args();print(json.dumps(prepare(a.source,a.parent,a.cross,a.out),sort_keys=True,indent=2))
