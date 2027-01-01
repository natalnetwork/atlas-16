"""Read-only stable same-boot disk/partition receipt from synthetic kernel evidence."""
import argparse,ctypes as C,errno,os,subprocess,tempfile,time
from pathlib import Path
from test_atlas_vfat_device_scope import FIXTURE
from test_atlas_vfat_exchange import ROOT,P,GUARD,Result,MAX,OK
from test_atlas_vfat_intent_replace import RECEIPT,Outcome,Observation
from test_atlas_vfat_intent import MARKER
BOOT_PATH='/proc/sys/kernel/random/boot_id'
BOOT_A=b'01234567-89ab-cdef-0123-456789abcdef\n';BOOT_B=b'11234567-89ab-cdef-0123-456789abcdef\n'
FIX=FIXTURE.replace('static char fake_sysfs[PATH_MAX],fake_swaps[PATH_MAX];','static char fake_sysfs[PATH_MAX],fake_swaps[PATH_MAX],fake_boot[PATH_MAX];')
FIX=FIX.replace('if(!strcmp(p,"/proc/swaps"))','if(!strcmp(p,"'+BOOT_PATH+'"))return __real_open(fake_boot,flags);\n    if(!strcmp(p,"/proc/swaps"))')
FIX=FIX.replace('!strcmp(p,fake_swaps))','!strcmp(p,fake_swaps)||!strcmp(p,fake_boot))')
FIX=FIX.replace('static int fake_fs_wrong,fake_proc_wrong;','static int fake_fs_wrong,fake_proc_wrong,fake_boot_wrong;').replace('return rc;\n}', 'if(!rc&&len>=0&&!strcmp(p,fake_boot)&&fake_boot_wrong)s->f_type=TMPFS_MAGIC;\n    return rc;\n}')
FIX+='\nvoid fixture_boot_wrong(int wrong){fake_boot_wrong=wrong;}\nvoid fixture_set_boot(const char *p){assert(strlen(p)<sizeof fake_boot);strcpy(fake_boot,p);}\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'Software/tools/atlas_vfat_volume_receipt.c');p.add_argument('--scope-source',type=Path,default=ROOT/'Software/tools/atlas_vfat_device_scope.c');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);fixture=d/'fixture.c';fixture.write_text(FIX);so=d/'a.so';base=ROOT/'Software/tools'
  sources=[fixture,a.scope_source,base/'atlas_vfat_release.c',base/'atlas_vfat_exchange.c',base/'atlas_vfat_recovery_digest.c',base/'atlas_vfat_intent.c',base/'atlas_vfat_intent_replace.c',a.source]
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(base),*[str(x) for x in sources if x.exists()],'-Wl,--wrap=open','-Wl,--wrap=fsync','-Wl,--wrap=fstatfs','-lcrypto','-o',str(so)],check=True)
  l=C.CDLL(str(so));op=getattr(l,'atlas_vfat_volume_receipt_open',None);obs=getattr(l,'atlas_vfat_volume_receipt_observe',None);close=getattr(l,'atlas_vfat_volume_receipt_close',None);assert op and obs and close,'independently scope-bound volume receipt provider missing'
  op.argtypes=[P,C.POINTER(P)];op.restype=C.c_int;obs.argtypes=[P,C.c_int,P];obs.restype=C.c_int;close.argtypes=[P];close.restype=None
  l.fixture_mount.argtypes=[C.c_char_p];l.fixture_mount.restype=P;l.atlas_vfat_mount_close.argtypes=[P];l.fixture_set_evidence.argtypes=[C.c_char_p];l.fixture_set_sysfs.argtypes=[C.c_char_p,C.c_char_p];l.fixture_set_boot.argtypes=[C.c_char_p]
  base_record=b'19 12 0:34 / / rw - overlay overlay rw\n';header=b'Filename\t\t\t\tType\t\tSize\t\tUsed\t\tPriority\n'
  class F:
   def __init__(self,name):
    root=d/name;root.mkdir();self.ext=root/'ext';self.ext.mkdir();self.sys=root/'sys';self.dev=self.sys/'dev/block';self.dev.mkdir(parents=True);self.disk=self.sys/'devices/block/sdb';self.disk.mkdir(parents=True);self.part=self.disk/'sdb1';self.part.mkdir()
    for path,files in ((self.disk,{'dev':'8:16','diskseq':'555','size':'4096'}),(self.part,{'dev':'8:17','partition':'1','start':'16','size':'1000'})):
     for n,v in files.items():(path/n).write_text(v+'\n')
     (path/'holders').mkdir()
    (self.disk/'slaves').mkdir();(self.dev/'8:16').symlink_to(self.disk);(self.dev/'8:17').symlink_to(self.part)
    self.swap=root/'swaps';self.swap.write_bytes(header);self.boot=root/'boot';self.boot.write_bytes(BOOT_A);self.mountinfo=root/'mountinfo';self.line=b'42 19 8:17 / '+os.fsencode(self.ext)+b' rw,nosuid,nodev,noexec - vfat /dev/sdb1 rw\n';self.mountinfo.write_bytes(base_record+self.line)
    self.m=P(l.fixture_mount(os.fsencode(self.ext)));self.fd=os.open(self.ext,os.O_RDONLY|os.O_DIRECTORY);self.ctx=P()
    l.fixture_set_evidence(os.fsencode(self.mountinfo));l.fixture_set_sysfs(os.fsencode(self.sys),os.fsencode(self.swap));l.fixture_set_boot(os.fsencode(self.boot))
   def open(self,good=True):
    rc=op(self.m,C.byref(self.ctx));assert (rc==0)==good and bool(self.ctx)==good,(rc,good)
   def observe(self,fd=None):
    b=(C.c_uint8*32)(*([123]*32));rc=obs(self.ctx,self.fd if fd is None else fd,b)
    assert bool(any(b))==(rc==0),(rc,bytes(b));return rc,bytes(b)
   def close(self):
    if self.ctx:close(self.ctx)
    l.atlas_vfat_mount_close(self.m);os.close(self.fd)
  f=F('same');f.open();rc,first=f.observe();assert rc==0 and f.observe()==(0,first)
  # Explicitly new mount admission in same kernel boot and same block inventory
  # yields same receipt, not a process-local admission number.
  close(f.ctx);l.atlas_vfat_mount_close(f.m);f.m=P(l.fixture_mount(os.fsencode(f.ext)));f.open();assert f.observe()==(0,first)
  close(f.ctx);f.boot.write_bytes(BOOT_B);f.open();rc,second=f.observe();assert rc==0 and second!=first;f.close()
  f=F('fresh-diskseq');f.open();_,before=f.observe();close(f.ctx);(f.disk/'diskseq').write_text('556\n');f.open();assert f.observe()[1]!=before;f.close()
  for name,change in [('diskseq',lambda f:(f.disk/'diskseq').write_text('556\n')),('partition-start',lambda f:(f.part/'start').write_text('17\n')),('boot',lambda f:f.boot.write_bytes(BOOT_B)),('swap',lambda f:f.swap.write_bytes(header+b'/dev/sdb1 partition 100 0 -2\n')),('alias',lambda f:f.mountinfo.write_bytes(base_record+f.line+b'43 19 8:17 / /alias rw - vfat /dev/sdb1 rw\n')),('holder',lambda f:(f.disk/'holders/dm-0').symlink_to(f.part)),('lost-root',lambda f:(f.dev/'8:17').unlink())]:
   f=F(name);f.open();assert f.observe()[0]==0;change(f);assert f.observe()[0]!=0;assert f.observe()[0]!=0;f.close()
  for name,boot in [('bad-uuid',b'no\n'),('upper',BOOT_A.upper()),('zero',b'00000000-0000-0000-0000-000000000000\n'),('extra',BOOT_A+b'x')]:
   f=F(name);f.boot.write_bytes(boot);f.open(False);f.close()
  f=F('sticky');f.open();(f.disk/'diskseq').write_text('556\n');assert f.observe()[0]!=0;(f.disk/'diskseq').write_text('555\n');assert f.observe()[0]!=0;f.close()
  f=F('foreign-fd');f.open();other=os.open(d,os.O_RDONLY|os.O_DIRECTORY);assert f.observe(other)[0]!=0 and f.observe()[0]!=0;os.close(other);f.close()
  f=F('wrong-file-system');f.boot.write_bytes(BOOT_A);l.fixture_boot_wrong(1);f.open(False);l.fixture_boot_wrong(0);f.close()
  # Concrete composition with actual C provider and retained journal;
  # only synthetic sysfs/mount metadata, ordinary disposable file I/O.
  opx=l.atlas_vfat_exchange_open;opx.argtypes=[P,C.POINTER(P)];opx.restype=Result;l.atlas_vfat_exchange_close.argtypes=[P]
  replace=l.atlas_vfat_intent_replace_guarded;replace.argtypes=[P,C.c_char_p,P,C.c_size_t,P,C.c_size_t,C.c_int,GUARD,P,P,RECEIPT,P,C.POINTER(Outcome)];replace.restype=C.c_int
  recover=l.atlas_vfat_intent_inspect_guarded;recover.argtypes=[C.c_int,GUARD,P,RECEIPT,P,C.c_int,GUARD,P,P,C.POINTER(Observation)];recover.restype=C.c_int
  rcp=RECEIPT(('atlas_vfat_volume_receipt_observe',l));eg=GUARD(('atlas_vfat_mount_guard',l));txn=bytes(range(1,17))
  f=F('actual-composition');f.open();f.ext.joinpath('PC.TXT').write_bytes(b'old');jr=d/'journal';jr.mkdir(mode=0o700);jfd=os.open(jr,os.O_RDONLY|os.O_DIRECTORY);x=P();assert opx(f.m,C.byref(x)).code==OK
  @GUARD
  def jg(_,fd):
   a=os.fstat(fd);b=jr.stat();return 0 if (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino) else errno.ESTALE
  samples=0
  @RECEIPT
  def counted(ctx,fd,out):
   nonlocal samples
   samples+=1;return rcp(ctx,fd,out)
  data=bytes(range(256))*16384;out=Outcome();t=time.monotonic();z=replace(x,b'PC.TXT',b'old',3,data,len(data),jfd,jg,None,txn,counted,f.ctx,C.byref(out));elapsed=time.monotonic()-t
  assert samples>10
  assert z==OK and out.intent_persisted and out.replacement_started and f.ext.joinpath('PC.TXT').read_bytes()==data and (jr/MARKER).stat().st_size==184
  observation=Observation();assert recover(f.fd,eg,f.m,rcp,f.ctx,jfd,jg,None,txn,C.byref(observation))==OK and observation.report.state==5
  # Reopened process receipt in the same simulated kernel boot works.
  l.atlas_vfat_exchange_close(x);close(f.ctx);f.open();assert recover(f.fd,eg,f.m,rcp,f.ctx,jfd,jg,None,txn,C.byref(observation))==OK
  close(f.ctx);f.boot.write_bytes(BOOT_B);f.open();assert recover(f.fd,eg,f.m,rcp,f.ctx,jfd,jg,None,txn,C.byref(observation))!=OK and bytes(observation.report)==bytes(C.sizeof(observation.report))
  os.close(jfd);f.close();print(f'Actual 4 MiB same-boot fixture replacement provider samples={samples}, wall seconds={elapsed:.3f}; not real USB/HPS or guest cycles')
  print('PASS 17 scoped receipt and concrete replacement/recovery groups; synthetic kernel metadata')
if __name__=='__main__':main()
