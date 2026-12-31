"""Actual privileged broker and actual C/RTL file service composition.
Test-only sysfs/procfs/namespace and privilege evidence; real regular
directories, actual durable native service and pinned ROM RTL.
All namespace, propagation and unmount syscalls are wrapped, never real.
"""
import argparse,ctypes as C,os,errno,tempfile,hashlib,struct,sys,threading,traceback
from pathlib import Path
from test_atlas_vfat_device_scope import FIXTURE, P, Result, PRESENT, ABSENT, BUSY, PROPAGATING
from test_atlas_file_hps_service import load_service,ServiceNativePeer,ManagedServiceNativePeer,builds,compile_core,app_prepare,streamapp,Linked,OK,DENIED,NEEDS,Ingress
ROOT=Path(__file__).resolve().parents[1]
GOOD,REFUSED,FENCED,SERVICE_BUSY,PREP_FAIL,UNCERTAIN=range(6)
# Only syscall and kernel metadata substitution, not a fake lease or guard.
FIXTURE=FIXTURE.replace('static char evidence[PATH_MAX];','''static char evidence[PATH_MAX];
static char ns_old[PATH_MAX],ns_new[PATH_MAX],fixture_root[PATH_MAX];
static int new_ns,namespace_calls,private_calls,ns_mode,uid_bad,lose_namespace,watch_sync,sync_seen,late_share;
static const char *current_ns_path(void){return new_ns?ns_new:ns_old;}
''')
FIXTURE=FIXTURE.replace('if(!strcmp(p,"/proc/swaps"))','if(!strcmp(p,"/proc/self/ns/mnt"))return __real_open(current_ns_path(),flags);\n    if(!strcmp(p,"/proc/swaps"))')
FIXTURE=FIXTURE.replace('if(!strcmp(p,evidence)||!strcmp(p,fake_swaps))s->f_type=fake_proc_wrong?TMPFS_MAGIC:PROC_SUPER_MAGIC;','''if(!strcmp(p,evidence)||!strcmp(p,fake_swaps))s->f_type=fake_proc_wrong?TMPFS_MAGIC:PROC_SUPER_MAGIC;
        if(!strcmp(p,ns_old)||!strcmp(p,ns_new))s->f_type=NSFS_MAGIC;''')
FIXTURE=FIXTURE.replace('return __real_fsync(fd);}', 'int rc=__real_fsync(fd);if(!rc&&watch_sync){sync_seen=1;if(late_share){int f=__real_open(evidence,O_WRONLY|O_APPEND|O_CLOEXEC);assert(f>=0);const char row[]="47 19 0:70 / /shared rw shared:9 - tmpfs tmpfs rw\\n";assert(write(f,row,sizeof row-1)==sizeof row-1);close(f);late_share=0;}}return rc;}' )
EXT=r'''
#include "atlas_vfat_admin_broker.h"
#include <sys/mount.h>
#include <sched.h>
static int calls,sys_error,post_kind,path_bad,deny_fresh;
static char mount_path[PATH_MAX];
static const char root_row[]="19 12 0:34 / / rw - overlay overlay rw\n";
static const char sibling_row[]="43 19 8:18 / /sibling rw - ext4 /dev/sdb2 rw\n";
void fixture_broker_config(const char *root,const char *old,const char *new,const char *path,int mode,int uid,int error,int post,int lost){
    assert(strlen(root)<sizeof fixture_root&&strlen(old)<sizeof ns_old&&strlen(new)<sizeof ns_new&&strlen(path)<sizeof mount_path);
    strcpy(fixture_root,root);strcpy(ns_old,old);strcpy(ns_new,new);strcpy(mount_path,path);
    namespace_calls=private_calls=calls=0;watch_sync=sync_seen=late_share=0;new_ns=0;ns_mode=mode;uid_bad=uid;sys_error=error;post_kind=post;lose_namespace=lost;path_bad=deny_fresh=0;
}
int fixture_namespace_calls(void){return namespace_calls;}
int fixture_private_calls(void){return private_calls;}
int fixture_unmount_calls(void){return calls;}
void fixture_lose_namespace(void){new_ns=0;}
void fixture_watch_sync(int share){watch_sync=1;late_share=share;}
int fixture_sync_seen(void){return sync_seen;}
int __wrap_unshare(int flags){
    ++namespace_calls;assert(flags==CLONE_NEWNS);
    if(ns_mode==1){errno=EPERM;return -1;}
    if(ns_mode!=2)new_ns=1;
    return 0;
}
int __wrap_mount(const char *source,const char *target,const char *type,unsigned long flags,const void *data){
    ++private_calls;assert(!source&&!strcmp(target,"/")&&!type&&flags==(MS_REC|MS_PRIVATE)&&!data);
    if(ns_mode==3){errno=EPERM;return -1;}
    return 0;
}
int __wrap_umount2(const char *path,int flags){
    ++calls;assert(!strcmp(path,mount_path)&&flags==UMOUNT_NOFOLLOW);
    if(post_kind){
        int fd=__real_open(evidence,O_WRONLY|O_TRUNC|O_CLOEXEC);assert(fd>=0);
        assert(write(fd,root_row,sizeof root_row-1)==sizeof root_row-1);
        if(post_kind==2)assert(write(fd,sibling_row,sizeof sibling_row-1)==sizeof sibling_row-1);
        close(fd);
    }
    if(lose_namespace)new_ns=0;
    if(sys_error){errno=sys_error;return -1;}return 0;
}
int __real_stat(const char *,struct stat *);
int __wrap_stat(const char *path,struct stat *s){
    return __real_stat(!strcmp(path,"/proc/self/ns/mnt")?current_ns_path():path,s);
}
int __real_fstat(int,struct stat *);
int __real_fstatat(int,const char *,struct stat *,int);
static int under_root(const char *p){
    size_t n=strlen(fixture_root);
    return n&&!strncmp(p,fixture_root,n)&&(p[n]==0||p[n]=='/');
}
static int fd_path(int fd,char path[PATH_MAX]){
    char n[64];snprintf(n,sizeof n,"/proc/self/fd/%d",fd);
    ssize_t len=readlink(n,path,PATH_MAX-1);if(len<0)return 0;path[len]=0;return 1;
}
int __wrap_fstat(int fd,struct stat *s){
    int rc=__real_fstat(fd,s);char path[PATH_MAX];
    if(!rc&&fd_path(fd,path)){
        if(under_root(path))s->st_uid=0; /* real disposable test files/dirs owned by fixture root role */
        size_t l=strlen(path);
        if(S_ISDIR(s->st_mode)&&(!strcmp(path,"/")||(!strncmp(mount_path,path,l)&&mount_path[l]=='/'))){
            s->st_uid=0;s->st_mode&=~(S_IWGRP|S_IWOTH);
            if(path_bad&&!strcmp(path,"/tmp"))s->st_mode|=S_IWOTH;
        }
    }
    return rc;
}
int __wrap_fstatat(int fd,const char *path,struct stat *s,int flags){
    int rc=__real_fstatat(fd,path,s,flags);char dir[PATH_MAX];
    if(!rc&&fd_path(fd,dir)&&under_root(dir))s->st_uid=0;
    return rc;
}
uid_t __wrap_getuid(void){return uid_bad?1000:0;}
uid_t __wrap_geteuid(void){return uid_bad?1000:0;}
int atlas_vfat_mount_open(const char *p,uint64_t id,uint32_t major,uint32_t minor,atlas_vfat_mount **out){
    *out=NULL;if(deny_fresh||strcmp(p,mount_path)||id!=42||major!=8||minor!=17)return AVM_CHANGED;
    *out=fixture_mount(p);return AVM_OK;
}
'''
class BResult(C.Structure):
    _fields_=[(x,C.c_int) for x in ("code","scope","prepare_code","prepare_error","unmount_code","unmount_error","service_code")]
def setup(l,d,kind):
    d.mkdir();root=d/"volume";root.mkdir();sy=d/"sys";dev=sy/"dev"/"block";dev.mkdir(parents=True)
    disk=sy/"devices"/"block"/"sdb";disk.mkdir(parents=True)
    def attr(p,n,v):(p/n).write_text(v+"\n")
    attr(disk,"dev","8:16");attr(disk,"diskseq","555");attr(disk,"size","4096")
    (disk/"holders").mkdir();(disk/"slaves").mkdir();(dev/"8:16").symlink_to(disk)
    for no in (1,2):
        part=disk/f"sdb{no}";part.mkdir();attr(part,"dev",f"8:{16+no}");attr(part,"partition",str(no));attr(part,"start",str(no*100));attr(part,"size","100");(part/"holders").mkdir();(dev/f"8:{16+no}").symlink_to(part)
    old=d/"old-ns";new=d/"new-ns";old.write_text("old");new.write_text("new")
    swap=d/"swaps";swap.write_text("Filename Type Size Used Priority\n")
    evidence=d/"mountinfo";base=b"19 12 0:34 / / rw - overlay overlay rw\n"
    if kind=="propagating":base=base.replace(b" rw -",b" rw shared:7 -")
    record=b"42 19 8:17 / "+os.fsencode(root)+b" rw,nosuid,nodev,noexec - vfat /dev/sdb1 rw\n"
    evidence.write_bytes(base+record)
    l.fixture_set_evidence(os.fsencode(evidence));l.fixture_set_sysfs(os.fsencode(sy),os.fsencode(swap))
    mode={"unshare-fail":1,"unchanged-ns":2,"private-fail":3}.get(kind,0)
    error={"busy":errno.EBUSY,"interrupt":errno.EINTR}.get(kind,0)
    post=0 if error else 2 if kind=="late-sibling" else 1
    l.fixture_broker_config(*map(os.fsencode,(d,old,new,root)),mode,int(kind=="not-root"),error,post,int(kind=="namespace-loss"))
    return root,evidence,base,record
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--font",required=True,type=Path);a.add_argument("--iverilog-root",required=True,type=Path);a.add_argument("--case");a.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_vfat_admin_broker.c");args=a.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);fixture=d/"fixture.c";fixture.write_text(FIXTURE+EXT);tools=ROOT/"Software/tools"
        os.environ["ATLAS_HPS_CFLAGS"]=" ".join("-Wl,--wrap="+n for n in ("open","fsync","fstatfs","fstat","fstatat","stat","getuid","geteuid","unshare","mount","umount2"))
        l=load_service(d/"broker.so",[fixture,args.source,*[tools/n for n in ("atlas_vfat_device_scope.c","atlas_vfat_release.c","atlas_vfat_exchange.c","atlas_vfat_unmount_admin.c")]])
        sigs={
            "fixture_mount":([C.c_char_p],P),"fixture_set_evidence":([C.c_char_p],None),"fixture_set_sysfs":([C.c_char_p,C.c_char_p],None),
            "fixture_broker_config":([C.c_char_p]*4+[C.c_int]*5,None),"fixture_namespace_calls":([],C.c_int),
            "fixture_private_calls":([],C.c_int),"fixture_unmount_calls":([],C.c_int),"fixture_fail_sync":([C.c_int],None),"fixture_lose_namespace":([],None),"fixture_watch_sync":([C.c_int],None),"fixture_sync_seen":([],C.c_int),
            "atlas_vfat_exchange_open":([P,C.POINTER(P)],Result),"atlas_vfat_exchange_close":([P],None),"atlas_vfat_mount_close":([P],None),
            "atlas_vfat_admin_broker_enter":([C.POINTER(P)],C.c_int),"atlas_vfat_admin_broker_release":([P,P,C.POINTER(P),C.POINTER(P)],BResult),"atlas_vfat_admin_broker_close":([P],None),
            "atlas_vfat_admin_guard_held":([P,P],C.c_int)
        }
        for n,(av,rv) in sigs.items():
            f=getattr(l,n);f.argtypes=av;f.restype=rv
        # See native service fixture: actual pinned ROM and CPU transport.
        raw,labels,_=builds(args.font);assert hashlib.sha256(raw).hexdigest()=="9358da7750bd1376cf5016082bf653abffc7d5bed446d0d47359ae7c1d512a2b"
        rom=d/"rom";rom.write_text("".join(f"{w:04x}\n" for w in struct.unpack("<90112H",raw)))
        label_args=dict(entry="DOS1D_APP_BOUNDARY",return_="KEY_POLL",read="APP_READ",commit="APP_COMMIT",timer="TIMER_ISR",kernel="KERNEL_START",kernel_return="CONSOLE_STEP",call="SHELL_APP_RENDER_OK",done="DOS2K_DONE",trap="DOS2K_TRAP",page="DOS2K_PAGE",ret="DOS2K_RETURN_WRITE",crc="DOS2K_REQUEST_CRC",txpc="DOS2K_TRANSPORT",replycrc="DOS2K_CRC_INIT",semantic="DOS2K_RESPONSE_SEMANTIC",
          soft_req="DOS2L_REQUEST_SOFT",soft_reply="DOS2L_REPLY_SOFT",hw_start="DOS2L_CRC_DRIVER",hw_end="DOS2L_CRC_END",irqpc="DOS2L_CRC_PUSHED",pending="DOS2O_PENDING",resume="DOS2O_RESUME",pendwrite="DOS2O_PENDING_WRITE",
          app_first="SHELL_APP_BEGIN",app_loaded="SHELL_APP_LOADED",app_started="SHELL_APP_STARTED",app_render="SHELL_APP_RENDER",app_key="SHELL_APP_KEY",app_key_done="SHELL_APP_KEY_DONE",app_reply="DOS2X_REPLY_BODY",app_restore="SHELL_APP_RESTORE",app_toggle="SHELL_APP_TOGGLE",native_call="DOS2K_CALL",echo_start="DOS2W_ECHO_BEGIN",echo_end="DOS2W_ECHO_END",app_trap="DOS2W_TRAP",typed_trap="DOS2U_TRAP",loader_trap="DOS2R_LOADER_TRAP",owner_trap="DOS_OWNER_STOP",app_error="SHELL_APP_ERROR",x_restore="DOS2X_RESTORE_WRITE",y_echo_start="DOS2Y_ECHO_BEGIN",y_echo_end="DOS2Y_ECHO_END")
        cmd=compile_core(args.iverilog_root.resolve(),d/"rtl",True,False,True,grant=True,witness_labels=labels)+[f"+rom={rom}"]+[f"+{k.rstrip('_')}={labels[v][1]}" for k,v in label_args.items()]
        expected_enter={"not-root":(REFUSED,0,0),"multi-thread":(REFUSED,0,0),"unshare-fail":(FENCED,1,0),"unchanged-ns":(FENCED,1,0),"private-fail":(FENCED,1,1),"propagating":(FENCED,1,1)}
        expected_release={"normal":(GOOD,1),"sibling":(REFUSED,0),"service-active":(SERVICE_BUSY,0),"sync-fail":(PREP_FAIL,0),"busy":(UNCERTAIN,1),"interrupt":(UNCERTAIN,1),"late-sibling":(UNCERTAIN,1),"namespace-loss":(UNCERTAIN,1),"native-loss":(UNCERTAIN,1),"pre-unmount-native-loss":(UNCERTAIN,0),"late-share":(PREP_FAIL,0),"managed-normal":(GOOD,1),"managed-pending":(SERVICE_BUSY,0)}
        cases=[*expected_enter,*expected_release]
        for kind in cases:
            if args.case and args.case!=kind:continue
            pid=os.fork()
            if pid==0:
                try:
                    root,evidence,base,record=setup(l,d/kind,kind)
                    broker=P()
                    stop=threading.Event()
                    t=threading.Thread(target=stop.wait) if kind=="multi-thread" else None
                    if t:t.start()
                    rc=l.atlas_vfat_admin_broker_enter(C.byref(broker))
                    if t:stop.set();t.join()
                    if kind in expected_enter:
                        assert (rc,l.fixture_namespace_calls(),l.fixture_private_calls())==expected_enter[kind],(kind,rc,l.fixture_namespace_calls(),l.fixture_private_calls())
                        assert not broker;print("PASS broker enter",kind,flush=True);os._exit(0)
                    assert rc==GOOD and broker and l.fixture_namespace_calls()==l.fixture_private_calls()==1
                    extra=P();assert l.atlas_vfat_admin_broker_enter(C.byref(extra))==REFUSED and not extra
                    assert not l.atlas_vfat_admin_guard_held(None,None)
                    link=Linked(cmd);peer=(ManagedServiceNativePeer if kind.startswith("managed-") else ServiceNativePeer)(l,d/kind/"native",link,True)
                    m=P(l.fixture_mount(os.fsencode(root)));x=P()
                    assert l.atlas_vfat_exchange_open(m,C.byref(x)).code==OK
                    try:
                        app_prepare(peer,streamapp(b"NEW.BIN",b"xy",(b"x",b"y")))
                        assert peer.finish()==OK
                        if kind=="service-active":peer.bind()
                        pending=P()
                        if kind=="managed-pending":assert l.atlas_file_hps_owner_prepare(peer.service,7,C.byref(pending))==OK and pending
                        if kind=="sibling":evidence.write_bytes(base+record+b"43 19 8:18 / /sibling rw - ext4 /dev/sdb2 rw\n")
                        if kind=="sync-fail":l.fixture_fail_sync(1)
                        if kind=="native-loss":peer.grant_fault=lambda k,r,v:(v&~0x40,) if k=="R" and r==1 and l.fixture_unmount_calls() else None
                        if kind=="late-share":l.fixture_watch_sync(1)
                        if kind=="pre-unmount-native-loss":
                            l.fixture_watch_sync(0);reads=[]
                            def before_syscall(k,r,v):
                                if k=="R" and r==1 and l.fixture_sync_seen():
                                    reads.append(v)
                                    if len(reads)>=3:return (v&~0x40,)
                            peer.grant_fault=before_syscall
                        w=len(peer.grant_writes);ops=peer.bus.counts[0]
                        z=l.atlas_vfat_admin_broker_release(broker,peer.service,C.byref(m),C.byref(x))
                        assert (z.code,l.fixture_unmount_calls())==expected_release[kind],(kind,z.code,z.scope,z.prepare_code,z.unmount_code,z.service_code,l.fixture_unmount_calls())
                        # No native transport writes and no file generation edits during release.
                        assert len(peer.grant_writes)==w and peer.bus.counts[0]==ops
                        assert peer.store.read()==peer.old
                        peer.grant_fault=None
                        if kind in ("normal","managed-normal"):
                            assert z.scope==ABSENT and not m and not x
                            peer.bind(lease=1 if kind=="managed-normal" else 2);assert peer.finish()==OK
                        elif kind=="sibling":
                            assert z.scope==BUSY and m and x;peer.bind(lease=2);assert peer.finish()==OK
                        elif kind=="service-active":
                            assert m and x and peer.finish()==OK
                        elif kind=="managed-pending":
                            assert m and x and l.atlas_file_hps_owner_cancel(C.byref(pending))==OK and not pending
                        else:
                            g=Ingress(peer.boot,2,7);epoch=C.c_uint32(999);why=C.c_uint16()
                            assert l.atlas_file_hps_service_bind(peer.service,C.byref(g),peer.t,C.byref(epoch),C.byref(why))==DENIED
                            again=l.atlas_vfat_admin_broker_release(broker,peer.service,C.byref(m),C.byref(x))
                            assert again.code==FENCED
                        print("PASS broker native",kind,"scope",z.scope,"unmount",z.unmount_code,"service",z.service_code,"syscalls",l.fixture_unmount_calls(),flush=True)
                    finally:
                        if x:l.atlas_vfat_exchange_close(x)
                        if m:l.atlas_vfat_mount_close(m)
                        peer.close();l.atlas_vfat_admin_broker_close(broker)
                    os._exit(0)
                except BaseException:traceback.print_exc();os._exit(1)
            _,status=os.waitpid(pid,0);assert status==0,(kind,status)
        print("PASS requested broker groups; actual namespace and umount never invoked",flush=True)
if __name__=="__main__":main()
