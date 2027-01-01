/* PID1 inside disposable QEMU TCG guest ONLY. Never run on the host.
 * Actual Linux vfat VFS, actual proc/sys identity and synthetic raw image.
 * The guest is isolated from all host devices and has no network. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/magic.h>
#include <linux/mount.h>
#include <linux/stat.h>
#include <linux/fs.h>
#include <sys/ioctl.h>
#include <sys/sysmacros.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/statvfs.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>
#include "atlas_vfat_intent_replace.h"
#include "atlas_vfat_volume_receipt.h"
#include "atlas_vfat_clean_header.h"
#include "atlas_vfat_preflight.h"
#include "atlas_vfat_preflight_internal.h"
#include "atlas_vfat_attach_target.h"
#include "atlas_vfat_device_scope_internal.h"
#ifdef ATLAS_NATIVE_IMPORT_FIXTURE
#include "atlas_file_snapshot_import.h"
#include "atlas_file_mount_witness.h"
#include "atlas_file_store.h"
#endif

#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
/* Test-only observation faults. Actual mount stays read-only. No media
 * bytes modified; deny witness and after-check to test cleanup. */
static int fixture_hide_readonly,fixture_second_checker,fixture_check_count,fixture_ro_checks,fixture_ro_fail_after,fixture_ro_counting;
static int fixture_direct_count,fixture_direct_fail_after;
static int fixture_alias_after_sync,fixture_alias_after_read,fixture_alias_mounted;
static int fixture_alias_after_intent,fixture_cut_after_intent,fixture_cut_after_publish,fixture_cut_after_backup;
static dev_t fixture_intent_dev;static ino_t fixture_intent_ino;
int __real_fsync(int);
int __real_syncfs(int);
int __wrap_fsync(int fd){
    int rc=__real_fsync(fd);struct stat st;
    if(!rc&&fixture_cut_after_intent&&!fstat(fd,&st)&&S_ISDIR(st.st_mode)&&
       st.st_dev==fixture_intent_dev&&st.st_ino==fixture_intent_ino){
        struct stat rec;
        if(!fstatat(fd,"INTENT.AVI",&rec,AT_SYMLINK_NOFOLLOW)&&S_ISREG(rec.st_mode)&&rec.st_size==184){
            if(__real_syncfs(fd))return -1; /* internal synthetic ext4 only */
            puts("GUEST INTENT VIRTUAL CUT READY");fflush(stdout);
            for(;;)pause();
        }
    }
    if(!rc&&fixture_alias_after_intent&&!fstat(fd,&st)&&S_ISDIR(st.st_mode)&&
       st.st_dev==fixture_intent_dev&&st.st_ino==fixture_intent_ino){
        fixture_alias_after_intent=0;
        if(!mount(ATLAS_VFAT_ATTACH_TARGET_PATH,"/volume",NULL,MS_BIND,NULL))fixture_alias_mounted=1;
    }
    return rc;
}
int __wrap_syncfs(int fd){
    int rc=__real_syncfs(fd);
    if(!rc&&fixture_cut_after_backup){
        struct stat root,held,old,new_data,target;
        if(!stat(ATLAS_VFAT_ATTACH_TARGET_PATH,&root)&&!fstat(fd,&held)&&root.st_dev==held.st_dev&&root.st_ino==held.st_ino&&
           !fstatat(fd,"ATLASOLD.BAK",&old,AT_SYMLINK_NOFOLLOW)&&S_ISREG(old.st_mode)&&old.st_size==9000&&
           !fstatat(fd,"ATLASNEW.TMP",&new_data,AT_SYMLINK_NOFOLLOW)&&S_ISREG(new_data.st_mode)&&new_data.st_size==12000&&
           fstatat(fd,"INTENT.BIN",&target,AT_SYMLINK_NOFOLLOW)<0&&errno==ENOENT){
            puts("GUEST BACKUP VIRTUAL CUT READY");fflush(stdout);for(;;)pause();
        }
    }
    if(!rc&&fixture_cut_after_publish){
        struct stat root,held,file;
        if(!stat(ATLAS_VFAT_ATTACH_TARGET_PATH,&root)&&!fstat(fd,&held)&&root.st_dev==held.st_dev&&root.st_ino==held.st_ino&&
           !fstatat(fd,"INTENT.BIN",&file,AT_SYMLINK_NOFOLLOW)&&S_ISREG(file.st_mode)&&file.st_size==9000){
            puts("GUEST PUBLISH VIRTUAL CUT READY");fflush(stdout);for(;;)pause();
        }
    }
    if(!rc&&fixture_alias_after_sync){
        fixture_alias_after_sync=0;
        if(!mount(ATLAS_VFAT_ATTACH_TARGET_PATH,"/volume",NULL,MS_BIND,NULL))fixture_alias_mounted=1;
    }
    return rc;
}
ssize_t __real_pread64(int,void *,size_t,off64_t);
ssize_t __wrap_pread64(int fd,void *buf,size_t count,off64_t offset){
    int flags=fcntl(fd,F_GETFL);
    if(fixture_direct_fail_after&&flags>=0&&(flags&O_DIRECT)&&++fixture_direct_count>=fixture_direct_fail_after){errno=EIO;return -1;}
    ssize_t n=__real_pread64(fd,buf,count,offset);
    struct stat st;
    if(fixture_alias_after_read&&n==9&&offset==0&&!fstat(fd,&st)&&S_ISREG(st.st_mode)){
        fixture_alias_after_read=0;
        if(!mount(ATLAS_VFAT_ATTACH_TARGET_PATH,"/volume",NULL,MS_BIND,NULL))fixture_alias_mounted=1;
    }
    return n;
}
int __real_fstatvfs64(int,struct statvfs64 *);
int __wrap_fstatvfs64(int fd,struct statvfs64 *v){
    int rc=__real_fstatvfs64(fd,v);struct statfs fs;
    if(!rc&&!fstatfs(fd,&fs)&&(unsigned long)fs.f_type==MSDOS_SUPER_MAGIC){
        if(fixture_ro_counting||fixture_ro_fail_after)++fixture_ro_checks;
        if(fixture_hide_readonly||(fixture_ro_fail_after&&fixture_ro_checks>=fixture_ro_fail_after))
            v->f_flag&=~ST_RDONLY;
    }
    return rc;
}
int __real_atlas_vfat_offline_run(int,int,const uint8_t[32],uint32_t,unsigned,struct atlas_vfat_offline_report *);
int __wrap_atlas_vfat_offline_run(int d,int c,const uint8_t pin[32],uint32_t n,unsigned ms,struct atlas_vfat_offline_report *out){
    if(fixture_second_checker&&++fixture_check_count==2){memset(out,0,sizeof *out);return AVO_CHECK_REFUSED;}
    return __real_atlas_vfat_offline_run(d,c,pin,n,ms,out);
}
#endif
static void shutdown_guest(int ok){puts(ok?"ATLAS VFAT VIRTUAL KERNEL PASS":"ATLAS VFAT VIRTUAL KERNEL FAIL");fflush(stdout);sync();reboot(RB_POWER_OFF);_exit(ok?0:1);}
#define NEED(x) do{if(!(x)){printf("FAIL line %d: %s errno=%d\n",__LINE__,#x,errno);shutdown_guest(0);}}while(0)
static void mod(const char *n){char path[128];int k=snprintf(path,sizeof path,"/modules/%s.ko",n);NEED(k>0&&(size_t)k<sizeof path);int fd=open(path,O_RDONLY|O_CLOEXEC);NEED(fd>=0);int r=(int)syscall(SYS_finit_module,fd,"",0);if(r&&errno!=EEXIST){printf("module %s errno=%d\n",n,errno);shutdown_guest(0);}NEED(!close(fd));}
static int jguard(void *path,int fd){struct stat a,b;return stat(path,&a)||fstat(fd,&b)||a.st_dev!=b.st_dev||a.st_ino!=b.st_ino?ESTALE:0;}
static int journal(const char *p){NEED(!mkdir(p,0700));int fd=open(p,O_RDONLY|O_DIRECTORY|O_CLOEXEC);NEED(fd>=0);return fd;}
static int empty_bytes(const void *p,size_t n){const unsigned char *b=p;for(size_t i=0;i<n;++i)if(b[i])return 0;return 1;}
static int guest_mode(void){char b[4096];int fd=open("/proc/cmdline",O_RDONLY|O_CLOEXEC);NEED(fd>=0);ssize_t n=read(fd,b,sizeof b-1);NEED(n>0&&n<(ssize_t)sizeof b-1);NEED(!close(fd));b[n]=0;
 if(strstr(b," atlas_journal=offline_writer_powercut_replace_inspect"))return 47;
 if(strstr(b," atlas_journal=offline_writer_powercut_replace"))return 46;
 if(strstr(b," atlas_journal=offline_writer_powercut_post"))return 44;
 if(strstr(b," atlas_journal=offline_writer_powercut_inspect"))return 43;
 if(strstr(b," atlas_journal=offline_writer_powercut"))return 42;
 if(strstr(b," atlas_journal=offline_writer_intent_alias"))return 41;
 if(strstr(b," atlas_journal=offline_writer_intent"))return 40;
 if(strstr(b," atlas_journal=offline_writer_list_fault"))return 36;
 if(strstr(b," atlas_journal=offline_writer_read_fault"))return 37;
 if(strstr(b," atlas_journal=offline_writer_busy"))return 38;
 if(strstr(b," atlas_journal=offline_writer_max"))return 39;
 if(strstr(b," atlas_journal=offline_writer_pre_alias"))return 33;
 if(strstr(b," atlas_journal=offline_writer_post_alias"))return 34;
 if(strstr(b," atlas_journal=offline_writer_enable_fault"))return 35;
 if(strstr(b," atlas_journal=offline_writer"))return 32;
 if(strstr(b," atlas_journal=offline_attached_moved"))return 31;
 if(strstr(b," atlas_journal=offline_attached_refuse"))return 29;
 if(strstr(b," atlas_journal=offline_attached_busy"))return 30;
 if(strstr(b," atlas_journal=offline_attached_fault"))return 28;
 if(strstr(b," atlas_journal=offline_attached"))return 27;
 if(strstr(b," atlas_journal=offline_attach_target"))return 26;
 if(strstr(b," atlas_journal=offline_staged_pre_fault"))return 24;
 if(strstr(b," atlas_journal=offline_staged_scope_fault"))return 25;
 if(strstr(b," atlas_journal=offline_staged_fault"))return 23;
 if(strstr(b," atlas_journal=offline_staged"))return 22;
 if(strstr(b," atlas_journal=offline_reconfigure_exchange"))return 21;
 if(strstr(b," atlas_journal=offline_reconfigure"))return 20;
 if(strstr(b," atlas_journal=offline_cli_list"))return 18;
 if(strstr(b," atlas_journal=offline_cli_capture"))return 19;
 if(strstr(b," atlas_journal=offline_list"))return 17;
 if(strstr(b," atlas_journal=offline_import"))return 16;
 if(strstr(b," atlas_journal=offline_capture"))return 15;
 if(strstr(b," atlas_journal=offline_cli_corrupt"))return 14;
 if(strstr(b," atlas_journal=offline_cli_handoff"))return 13;
 if(strstr(b," atlas_journal=offline_cli_verify"))return 12;
 if(strstr(b," atlas_journal=offline_handoff_recheck"))return 11;
 if(strstr(b," atlas_journal=offline_handoff_fault"))return 10;
 if(strstr(b," atlas_journal=offline_handoff_corrupt"))return 9;
 if(strstr(b," atlas_journal=offline_handoff"))return 8;
 if(strstr(b," atlas_journal=offline_sandbox"))return 7;
 if(strstr(b," atlas_journal=offline_corrupt"))return 6;
 if(strstr(b," atlas_journal=offline_clean"))return 5;
 if(strstr(b," atlas_journal=inspect_preflight"))return 4;
 if(strstr(b," atlas_journal=inspect"))return 2;
 if(strstr(b," atlas_journal=persist"))return 1;
 if(strstr(b," atlas_journal=cut"))return 3;
 return 0;}
static void observed_identity(uint32_t *maj,uint32_t *min,uint64_t *seq){
    /* Guest-only independent operator observation. No writes, no mount. */
    struct stat st;int fd=open("/dev/vda",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    NEED(fd>=0&&!fstat(fd,&st)&&S_ISBLK(st.st_mode));
    NEED(!ioctl(fd,BLKGETDISKSEQ,seq)&&*seq);
    NEED(!close(fd));*maj=major(st.st_rdev);*min=minor(st.st_rdev);
}
static int preflight(void){
    uint32_t maj,min;uint64_t seq;observed_identity(&maj,&min,&seq);
    atlas_vfat_preflight *p=NULL;
    int x=atlas_vfat_preflight_open("../vda",maj,min,seq,&p);NEED(x==AVPF_INVALID&&!p);
    x=atlas_vfat_preflight_open("null",maj,min,seq,&p);NEED(x==AVPF_CHANGED&&!p);
    x=atlas_vfat_preflight_open("vda",maj,min,seq+1,&p);NEED(x==AVPF_CHANGED&&!p);
    NEED(!symlink("/dev/vda","/dev/atlas-vda-symlink"));
    x=atlas_vfat_preflight_open("atlas-vda-symlink",maj,min,seq,&p);NEED(x==AVPF_CHANGED&&!p);
    NEED(!unlink("/dev/atlas-vda-symlink"));
    /* Isolated guest node-replacement fixture, same rdev but new inode.
     * Moving the pinned node does not change it; named identity must. */
    NEED(!mknod("/dev/atlas-vda-alias",S_IFBLK|0600,makedev(maj,min)));
    x=atlas_vfat_preflight_open("atlas-vda-alias",maj,min,seq,&p);NEED(x==AVPF_HELD_SCOPE_ONLY&&p);
    NEED(!rename("/dev/atlas-vda-alias","/dev/atlas-vda-old"));
    NEED(!mknod("/dev/atlas-vda-alias",S_IFBLK|0600,makedev(maj,min)));
    NEED(atlas_vfat_preflight_check(p)==AVPF_CHANGED);
    NEED(!unlink("/dev/atlas-vda-alias")&&!rename("/dev/atlas-vda-old","/dev/atlas-vda-alias"));
    NEED(atlas_vfat_preflight_check(p)==AVPF_CHANGED);
    atlas_vfat_preflight_close(p);p=NULL;NEED(!unlink("/dev/atlas-vda-alias"));
    puts("GUEST replaced same-device node fenced; symlink refused");
    x=atlas_vfat_preflight_open("vda",maj,min,seq,&p);
    printf("GUEST exclusive unmounted scope code=%d\n",x);NEED(x==AVPF_HELD_SCOPE_ONLY&&p);
    int competitor=open("/dev/vda",O_RDONLY|O_EXCL|O_CLOEXEC);NEED(competitor<0&&errno==EBUSY);puts("GUEST competing exclusive block open refused");
    NEED(atlas_vfat_preflight_check(p)==AVPF_HELD_SCOPE_ONLY);
    struct atlas_vfat_header_report r;int ret=AVFH_INVALID;
    x=atlas_vfat_preflight_header(p,&ret,&r);
    printf("GUEST pre-mount header code=%d\n",ret);
    if(ret==AVFH_CLEAR)NEED(x==AVPF_HELD_SCOPE_ONLY&&atlas_vfat_preflight_check(p)==AVPF_HELD_SCOPE_ONLY);
    else {NEED(x==AVPF_HEADER_REFUSED&&empty_bytes(&r,sizeof r));NEED(atlas_vfat_preflight_check(p)==AVPF_HEADER_REFUSED);}
    atlas_vfat_preflight_close(p);
    return ret;
}
#ifdef ATLAS_NATIVE_IMPORT_FIXTURE
static void read_digest(const char *path,uint8_t out[32]){
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);NEED(fd>=0);
    uint8_t one;
    NEED(read(fd,out,32)==32&&read(fd,&one,1)==0&&!close(fd));
}
static int guest_native_import(atlas_vfat_provisional_ro *ro){
    /* QEMU built-in RNG is a synthetic guest entropy source. Do not
     * lower the production getrandom requirement or inject guessed seed. */
    mod("virtio-rng");uint8_t probe;int entropy_ready=0;
    for(unsigned i=0;i<100;++i){
        if(getrandom(&probe,1,GRND_NONBLOCK)==1){entropy_ready=1;break;}
        NEED(errno==EAGAIN||errno==EINTR);usleep(100000);
    }
    NEED(entropy_ready);puts("GUEST kernel entropy ready through synthetic virtio RNG");

    uint8_t wanted[32]={0x2b,0x07,0x81,0x10,0x57,0xdf,0x88,0x70,0x86,0xf0,0x6a,0x67,0xed,0xc6,0xeb,0xf9,0x11,0xde,0x8b,0x67,0x41,0x15,0x6e,0x7a,0x2e,0xb1,0x41,0x6a,0x4b,0x8b,0x1b,0x2e};
    uint8_t digest[32],initial[32],expected[32];size_t n=0;
    uint8_t *payload=malloc(ATLAS_VFAT_RO_CAPTURE_MAX),*back=malloc(ATLAS_VFAT_RO_CAPTURE_MAX);
    NEED(payload&&back);
    NEED(atlas_vfat_provisional_ro_capture(ro,"BIG.BIN",wanted,payload,ATLAS_VFAT_RO_CAPTURE_MAX,&n,digest)==AVRR_OK&&n==ATLAS_VFAT_RO_CAPTURE_MAX&&!memcmp(wanted,digest,32));
    read_digest("/expected-initial.sha256",initial);
    read_digest("/expected-import.sha256",expected);
    atlas_mount_witness *sw=NULL,*jw=NULL;
    NEED(atlas_mount_witness_open("/atlas-store",&sw)==AMW_OK&&atlas_mount_witness_open("/atlas-journal",&jw)==AMW_OK);
    int sfd=atlas_mount_witness_dup_fd(sw),jfd=atlas_mount_witness_dup_fd(jw);
    NEED(sfd>=0&&jfd>=0);
    atlas_store *store=NULL;
    NEED(atlas_store_open_guarded(sfd,3,NULL,0,NULL,0,NULL,NULL,atlas_mount_witness_guard,sw,&store)==FWR_OK);
    atlas_journal *journal=NULL;
    NEED(atlas_journal_open_guarded(jfd,1,NULL,NULL,atlas_mount_witness_guard,jw,&journal)==AJ_OK);
    close(sfd);close(jfd);
    atlas_durable_backend backend;atlas_fwr_result prior,current;
    NEED(atlas_store_backend(store,&backend)==0&&backend.inspect(backend.context,&prior)==0&&prior.code==FWR_OK&&!memcmp(prior.receipt.digest,initial,32));
    atlas_journal_snapshot snap;
    NEED(atlas_journal_state(journal,&snap)==AJ_OK&&snap.phase==AJ_CLEAR);
    atlas_durable *d=atlas_durable_create(journal,&backend,10000);NEED(d);
    /* Synthetic trusted local owner only. No board MMIO or native
     * transport authority is obtained from the external medium. */
    atlas_fwr_ingress ingress={snap.boot,1,1};uint32_t epoch=0;
    NEED(atlas_durable_bind(d,&ingress,&prior.receipt,0,&epoch)==FWR_OK&&epoch);
    struct atlas_snapshot_import_result result;
    int ir=atlas_file_snapshot_import(d,&ingress,epoch,"IMPORTED.BIN",payload,n,digest,&result);
    printf("GUEST import result=%d frames=%u wire=%u outcome=%u phase=%u OSerrno=%u\n",
       ir,result.frames,(unsigned)result.last_reply[6]+256u*result.last_reply[7],
       result.last_reply[22],result.last_reply[84],(unsigned)result.last_reply[86]+256u*result.last_reply[87]);
    NEED(ir==ASI_COMMITTED&&result.frames==8194);
    NEED(atlas_journal_state(journal,&snap)==AJ_OK&&snap.phase==AJ_RESOLVED&&snap.length==n&&!memcmp(snap.digest,digest,32)&&!strcmp(snap.name,"IMPORTED.BIN"));
    NEED(backend.inspect(backend.context,&current)==0&&current.code==FWR_OK&&current.receipt.generation==prior.receipt.generation+1&&!memcmp(current.receipt.digest,expected,32)&&!memcmp(snap.observed.digest,expected,32));
    size_t size=0;atlas_fwr_result detail;
    NEED(atlas_store_read_file(store,&current.receipt,"IMPORTED.BIN",back,ATLAS_VFAT_RO_CAPTURE_MAX,&size,&detail)==FWR_OK&&size==n&&!memcmp(payload,back,n));
    NEED(atlas_store_read_file(store,&current.receipt,"ORIGINAL.TXT",back,8,&size,&detail)==FWR_OK&&size==8&&!memcmp(back,"original",8));
    NEED(atlas_vfat_provisional_ro_check(ro)==AVPF_RO_DETACHED);
    NEED(atlas_durable_finish(d,&ingress,1)==AJ_OK);
    NEED(atlas_journal_state(journal,&snap)==AJ_OK&&snap.phase==AJ_CLEAR);
    atlas_durable_destroy(d);atlas_journal_close(journal);atlas_store_close(store);
    atlas_mount_witness_close(sw);atlas_mount_witness_close(jw);free(back);free(payload);
    return 1;
}
#endif
/* Experiment ONLY in this disposable PID1 VM; no production API,
 * no external device selector, and no per-mount write enable. */
struct fixture_direct_reader {int fd;uint32_t maj,min,sector;uint64_t seq,bytes;};
static int fixture_direct_read(void *ctx,uint64_t off,void *dst,size_t bytes){
    struct fixture_direct_reader *r=ctx;struct stat st;uint64_t seq=0,capacity=0;int sector=0;
    int flags=fcntl(r->fd,F_GETFL);
    if(flags<0||(flags&O_ACCMODE)!=O_RDONLY||!(flags&O_DIRECT)||
       fstat(r->fd,&st)||!S_ISBLK(st.st_mode)||major(st.st_rdev)!=r->maj||minor(st.st_rdev)!=r->min||
       ioctl(r->fd,BLKGETDISKSEQ,&seq)||seq!=r->seq||ioctl(r->fd,BLKGETSIZE64,&capacity)||capacity!=r->bytes||
       ioctl(r->fd,BLKSSZGET,&sector)||sector!=(int)r->sector||bytes!=r->sector||
       off%r->sector||off>r->bytes||bytes>r->bytes-off||off>INT64_MAX)return -1;
    void *aligned=NULL;if(posix_memalign(&aligned,4096,bytes))return -1;
    ssize_t n;unsigned retries=0;
    do{n=pread(r->fd,aligned,bytes,(off_t)off);}while(n<0&&errno==EINTR&&retries++<7);
    if(n==(ssize_t)bytes)memcpy(dst,aligned,bytes);
    free(aligned);return n==(ssize_t)bytes?0:-1;
}
static int guest_reconfigure_exchange_fixture(int m,const struct statx *original,atlas_vfat_unmounted_scope *scope,
    atlas_vfat_transition_witness *witness,struct fixture_direct_reader *raw){
    int target=open("/volume",O_PATH|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    NEED(target>=0);
    NEED(!syscall(SYS_move_mount,m,"",target,"",MOVE_MOUNT_F_EMPTY_PATH|MOVE_MOUNT_T_EMPTY_PATH));
    NEED(!close(target));
    struct statx sx;struct statvfs v;
    NEED(!statx(AT_FDCWD,"/volume",AT_SYMLINK_NOFOLLOW,STATX_MNT_ID|STATX_INO,&sx)&&
         sx.stx_mnt_id==original->stx_mnt_id&&sx.stx_dev_major==original->stx_dev_major&&
         sx.stx_dev_minor==original->stx_dev_minor);
    NEED(!statvfs("/volume",&v)&&(v.f_flag&ST_RDONLY));
    NEED(atlas_vfat_unmounted_scope_observe_attached_ro(scope,"/volume",sx.stx_mnt_id)==AVDS_PRESENT);
    NEED(atlas_vfat_unmounted_scope_observe_attached_ro(scope,"/volume",sx.stx_mnt_id)==AVDS_PRESENT);
    puts("GUEST original pre-mount disk inventory matches attached RO transition");
    NEED(atlas_vfat_transition_witness_check(witness,fixture_direct_read,raw,1)==AVFH_TRANSITION_MATCH);
    puts("GUEST direct four-sector same-mount pre-enable witness matched");

    atlas_vfat_mount *w=NULL;
    NEED(atlas_vfat_mount_open("/volume",sx.stx_mnt_id,sx.stx_dev_major,sx.stx_dev_minor,&w)==AVM_READONLY&&!w);
    /* Explicit final enable ONLY in the designated synthetic test.
     * Remain nodev/nosuid/noexec; exact mount ID cannot change. */
    struct mount_attr attr={.attr_clr=MOUNT_ATTR_RDONLY};
    NEED(!syscall(SYS_mount_setattr,m,"",AT_EMPTY_PATH,&attr,sizeof attr));
    NEED(!statvfs("/volume",&v)&&!(v.f_flag&ST_RDONLY)&&(v.f_flag&ST_NODEV)&&(v.f_flag&ST_NOSUID)&&(v.f_flag&ST_NOEXEC));
    NEED(!statx(AT_FDCWD,"/volume",AT_SYMLINK_NOFOLLOW,STATX_MNT_ID,&sx)&&sx.stx_mnt_id==original->stx_mnt_id);
    NEED(atlas_vfat_transition_witness_check(witness,fixture_direct_read,raw,1)==AVFH_TRANSITION_MATCH);
    puts("GUEST direct four-sector same-mount post-enable witness matched");
    NEED(atlas_vfat_unmounted_scope_observe_attached_rw(scope,"/volume",sx.stx_mnt_id)==AVDS_PRESENT);
    puts("GUEST original pre-mount disk inventory matches attached RW transition");
    NEED(atlas_vfat_mount_open("/volume",sx.stx_mnt_id,sx.stx_dev_major,sx.stx_dev_minor,&w)==AVM_OK);
    atlas_vfat_exchange *exchange=NULL;
    NEED(atlas_vfat_exchange_open(w,&exchange).code==AVX_OK&&exchange);
    struct atlas_vfat_exchange_entry files[AVX_MAX_FILES];size_t count=0;
    NEED(atlas_vfat_exchange_list(exchange,files,AVX_MAX_FILES,&count).code==AVX_OK&&count==1&&!strcmp(files[0].name,"KEEP.TXT"));
    const char contents[]="new verified file";char back[64];size_t bytes=0;
    NEED(atlas_vfat_exchange_create(exchange,"ATLAS.TXT",contents,strlen(contents)).code==AVX_OK);
    NEED(atlas_vfat_exchange_read(exchange,"ATLAS.TXT",back,sizeof back,&bytes).code==AVX_OK&&bytes==strlen(contents)&&!memcmp(contents,back,bytes));
    NEED(atlas_vfat_exchange_read(exchange,"KEEP.TXT",back,sizeof back,&bytes).code==AVX_OK&&bytes==9&&!memcmp(back,"preserved",9));
    NEED(atlas_vfat_exchange_prepare_eject(exchange).code==AVX_OK);
    NEED(atlas_vfat_unmounted_scope_observe_attached_rw(scope,"/volume",sx.stx_mnt_id)==AVDS_PRESENT);
    puts("GUEST original whole-disk receipt unchanged after guarded write and flush");
    atlas_vfat_exchange_close(exchange);atlas_vfat_mount_close(w);
    puts("GUEST exact same mount attached RO, then explicitly enabled and guarded write flushed");
    return 1;
}
static int guest_reconfigure_experiment(atlas_vfat_preflight *p,int checker,const uint8_t pin[32],int write_experiment){
    struct atlas_vfat_offline_report report;int detail;
    NEED(atlas_vfat_preflight_offline_check(p,checker,pin,15000,&detail,&report)==AVPF_HELD_SCOPE_ONLY);
    atlas_vfat_preflight_close(p);
    int raw=open("/dev/vda",O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_DIRECT);NEED(raw>=0);
    uint32_t maj,min;uint64_t seq,media_bytes=0;observed_identity(&maj,&min,&seq);
    NEED(!ioctl(raw,BLKGETSIZE64,&media_bytes)&&media_bytes);
    atlas_vfat_unmounted_scope *scope=NULL;
    NEED(atlas_vfat_unmounted_scope_open(maj,min,seq,media_bytes,&scope)==AVDS_ABSENT_SCOPE_ONLY);

    int sector=0;NEED(!ioctl(raw,BLKSSZGET,&sector)&&sector==512);
    struct fixture_direct_reader reader={raw,maj,min,(uint32_t)sector,seq,media_bytes};
    atlas_vfat_transition_witness *witness=NULL;
    NEED(atlas_vfat_transition_witness_open(fixture_direct_read,&reader,media_bytes,(uint32_t)sector,&witness)==AVFH_CLEAR&&witness);
    int fs=(int)syscall(SYS_fsopen,"vfat",FSOPEN_CLOEXEC);NEED(fs>=0);
    NEED(!syscall(SYS_fsconfig,fs,FSCONFIG_SET_STRING,"source","/dev/vda",0));
    NEED(!syscall(SYS_fsconfig,fs,FSCONFIG_SET_FLAG,"ro",NULL,0));
    NEED(!syscall(SYS_fsconfig,fs,FSCONFIG_SET_STRING,"errors","remount-ro",0));
    NEED(!syscall(SYS_fsconfig,fs,FSCONFIG_CMD_CREATE,NULL,NULL,0));
    int m=(int)syscall(SYS_fsmount,fs,FSMOUNT_CLOEXEC,MOUNT_ATTR_RDONLY|MOUNT_ATTR_NOSUID|MOUNT_ATTR_NODEV|MOUNT_ATTR_NOEXEC);
    NEED(m>=0&&!close(fs));struct statvfs v;struct statx sx,after;
    NEED(!fstatvfs(m,&v)&&(v.f_flag&ST_RDONLY));
    NEED(!statx(m,"",AT_EMPTY_PATH,STATX_MNT_ID,&sx)&&(sx.stx_mask&STATX_MNT_ID));
    NEED(atlas_vfat_transition_witness_check(witness,fixture_direct_read,&reader,0)==AVFH_TRANSITION_MATCH);
    fs=(int)syscall(SYS_fspick,m,"",FSPICK_CLOEXEC|FSPICK_EMPTY_PATH);
    NEED(fs>=0);
    NEED(!syscall(SYS_fsconfig,fs,FSCONFIG_SET_FLAG,"rw",NULL,0));
    int status=(int)syscall(SYS_fsconfig,fs,FSCONFIG_CMD_RECONFIGURE,NULL,NULL,0);
    printf("GUEST fsconfig same-superblock rw result=%d errno=%d\n",status,status?errno:0);
    NEED(!status&&!close(fs));
    NEED(!fstatvfs(m,&v)&&(v.f_flag&ST_RDONLY)&&(v.f_flag&ST_NODEV)&&(v.f_flag&ST_NOSUID)&&(v.f_flag&ST_NOEXEC));
    NEED(!statx(m,"",AT_EMPTY_PATH,STATX_MNT_ID,&after)&&after.stx_mnt_id==sx.stx_mnt_id);
    NEED(atlas_vfat_transition_witness_check(witness,fixture_direct_read,&reader,1)==AVFH_TRANSITION_MATCH);
    puts("GUEST same detached RO mount after reconfigure; primary FAT dirty=1");
    puts("GUEST direct four-sector transition witness matched");
    NEED(atlas_vfat_unmounted_scope_check(scope)==AVDS_ABSENT_SCOPE_ONLY);
    int attempt=openat(m,"MUSTNOT.TXT",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
    NEED(attempt<0&&errno==EROFS);
    if(write_experiment){
        NEED(guest_reconfigure_exchange_fixture(m,&sx,scope,witness,&reader));
        NEED(!close(m));
        NEED(!umount2("/volume",0));
    }else{
    fs=(int)syscall(SYS_fspick,m,"",FSPICK_CLOEXEC|FSPICK_EMPTY_PATH);
    NEED(fs>=0&&!syscall(SYS_fsconfig,fs,FSCONFIG_SET_FLAG,"ro",NULL,0)&&
        !syscall(SYS_fsconfig,fs,FSCONFIG_CMD_RECONFIGURE,NULL,NULL,0)&&!close(fs));
    NEED(!fstatvfs(m,&v)&&(v.f_flag&ST_RDONLY));
    NEED(!statx(m,"",AT_EMPTY_PATH,STATX_MNT_ID,&after)&&after.stx_mnt_id==sx.stx_mnt_id);
    NEED(atlas_vfat_transition_witness_check(witness,fixture_direct_read,&reader,0)==AVFH_TRANSITION_MATCH);
    puts("GUEST direct four-sector rollback witness matched");
    NEED(!close(m));
    }
    atlas_vfat_transition_witness_close(witness);
    NEED(!close(raw));
    atlas_vfat_unmounted_scope_close(scope);
    observed_identity(&maj,&min,&seq);p=NULL;
    NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
    NEED(atlas_vfat_preflight_offline_check(p,checker,pin,15000,&detail,&report)==AVPF_HELD_SCOPE_ONLY);
    atlas_vfat_preflight_close(p);
    puts(write_experiment?"GUEST synthetic FAT32 attach and guarded write experiment PASS":"GUEST synthetic FAT32 same-superblock reconfiguration experiment PASS");return 1;
}
static int expected_target(void){return open(ATLAS_VFAT_ATTACH_TARGET_PATH,O_PATH|O_CLOEXEC|O_NOFOLLOW);}
static void guest_attach_target_experiment(void){
    const char *path=ATLAS_VFAT_ATTACH_TARGET_PATH,*parent="/run/atlas16";
    atlas_vfat_attach_target *t=NULL;
    NEED(!mkdir("/run",0755)&&!mkdir(parent,0700)&&!mkdir(path,0700));
    int fd=expected_target();NEED(fd>=0);
    NEED(atlas_vfat_attach_target_open(-1,&t)==AVAT_INVALID&&!t);
    int wrong=open("/volume",O_PATH|O_CLOEXEC|O_NOFOLLOW);NEED(wrong>=0);
    /* Generic initramfs root is mode 01777; refuse it first. Only the
     * disposable fixture changes its own root permissions. */
    NEED(!chmod("/",01777));NEED(atlas_vfat_attach_target_open(fd,&t)==AVAT_UNSAFE&&!t);
    NEED(!chmod("/",0755));
    NEED(!fcntl(fd,F_SETFD,0));NEED(atlas_vfat_attach_target_open(fd,&t)==AVAT_INVALID&&!t);
    NEED(!fcntl(fd,F_SETFD,FD_CLOEXEC));
    int hidden=open("/run/atlas16/exchange/.HIDDEN",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
    NEED(hidden>=0&&!close(hidden)&&atlas_vfat_attach_target_open(fd,&t)==AVAT_NOT_EMPTY&&!t);
    NEED(!unlink("/run/atlas16/exchange/.HIDDEN"));
    NEED(atlas_vfat_attach_target_open(wrong,&t)==AVAT_CHANGED&&!t&&!close(wrong));
    NEED(atlas_vfat_attach_target_open(fd,&t)==AVAT_OK&&t&&!close(fd));
    NEED(atlas_vfat_attach_target_check(t)==AVAT_OK);
    NEED(!chmod(parent,0777));NEED(atlas_vfat_attach_target_check(t)==AVAT_UNSAFE);
    NEED(!chmod(parent,0700));NEED(atlas_vfat_attach_target_check(t)==AVAT_UNSAFE);atlas_vfat_attach_target_close(t);t=NULL;
    fd=expected_target();NEED(fd>=0&&atlas_vfat_attach_target_open(fd,&t)==AVAT_OK&&!close(fd));
    NEED(!rename(path,"/run/atlas16/exchange.old")&&!mkdir(path,0700));
    NEED(atlas_vfat_attach_target_check(t)==AVAT_CHANGED);
    NEED(!rmdir(path)&&!rename("/run/atlas16/exchange.old",path));
    NEED(atlas_vfat_attach_target_check(t)==AVAT_CHANGED);atlas_vfat_attach_target_close(t);t=NULL;
    fd=expected_target();NEED(fd>=0&&atlas_vfat_attach_target_open(fd,&t)==AVAT_OK&&!close(fd));
    int f=open("/run/atlas16/exchange/HIDDEN",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);NEED(f>=0&&!close(f));
    NEED(atlas_vfat_attach_target_check(t)==AVAT_NOT_EMPTY);NEED(!unlink("/run/atlas16/exchange/HIDDEN"));
    NEED(atlas_vfat_attach_target_check(t)==AVAT_NOT_EMPTY);atlas_vfat_attach_target_close(t);t=NULL;
    NEED(!mount("tmpfs",path,"tmpfs",MS_NOSUID|MS_NODEV|MS_NOEXEC,"mode=0700"));
    fd=expected_target();NEED(fd>=0&&atlas_vfat_attach_target_open(fd,&t)==AVAT_UNSAFE&&!t&&!close(fd));
    NEED(!umount2(path,0));
    NEED(!rmdir(path)&&!symlink("/volume",path));
    fd=expected_target();NEED(fd>=0&&atlas_vfat_attach_target_open(fd,&t)==AVAT_UNSAFE&&!t&&!close(fd));
    NEED(!unlink(path)&&!mkdir(path,0700));
    NEED(!rename(parent,"/run/atlas16.old")&&!symlink("/run/atlas16.old",parent));
    fd=expected_target();NEED(fd>=0&&atlas_vfat_attach_target_open(fd,&t)==AVAT_UNSAFE&&!t&&!close(fd));
    NEED(!unlink(parent)&&!rename("/run/atlas16.old",parent));
    fd=expected_target();NEED(fd>=0&&atlas_vfat_attach_target_open(fd,&t)==AVAT_OK&&!close(fd));
    NEED(!mount(NULL,"/",NULL,MS_SHARED,NULL));
    NEED(atlas_vfat_attach_target_check(t)==AVAT_UNSAFE);
    NEED(!mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL));
    NEED(atlas_vfat_attach_target_check(t)==AVAT_UNSAFE);atlas_vfat_attach_target_close(t);
    puts("GUEST fixed independently pinned empty target; changed path, symlink, mountroot, contents, unsafe ancestor and propagation fenced");
}
static void txn(uint8_t t[16],unsigned x){for(unsigned i=0;i<16;++i)t[i]=(uint8_t)(x+i);}
static void fixture_exact_read(const char *path,void *out,size_t bytes){
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);unsigned char extra;
    NEED(fd>=0&&read(fd,out,bytes)==(ssize_t)bytes&&read(fd,&extra,1)==0&&!close(fd));
}
static void fixture_exact_write(const char *path,const void *data,size_t bytes){
    int fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    NEED(fd>=0&&write(fd,data,bytes)==(ssize_t)bytes&&!fsync(fd)&&!close(fd));
}
static void fixture_persistent_journal(int readonly){
    mod("crc16");mod("crc32c_generic");mod("mbcache");mod("jbd2");mod("ext4");
    for(unsigned i=0;i<30&&access("/dev/vdb",F_OK);++i)usleep(100000);
    struct stat a,b;NEED(!stat("/dev/vda",&a)&&!stat("/dev/vdb",&b)&&S_ISBLK(a.st_mode)&&S_ISBLK(b.st_mode)&&a.st_rdev!=b.st_rdev);
    int fa=open("/dev/vda",O_RDONLY|O_CLOEXEC|O_NOFOLLOW),fb=open("/dev/vdb",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);uint64_t ca=0,cb=0;
    NEED(fa>=0&&fb>=0&&!ioctl(fa,BLKGETSIZE64,&ca)&&!ioctl(fb,BLKGETSIZE64,&cb)&&ca==64u*1024u*1024u&&cb==96u*1024u*1024u&&!close(fa)&&!close(fb));
    NEED(!mount("/dev/vdb","/journal","ext4",MS_NOSUID|MS_NODEV|MS_NOEXEC|(readonly?MS_RDONLY:0),NULL));
}
static void fixture_powercut_inspect(int pre,int replace){
    NEED(pre==AVFH_DIRTY);fixture_persistent_journal(1);
    uint8_t expected[32],id[16];char old_boot[37],current_boot[37];
    fixture_exact_read("/journal/EXPECTED.BIN",expected,sizeof expected);
    fixture_exact_read("/journal/BOOT.ID",old_boot,sizeof old_boot);
    fixture_exact_read("/proc/sys/kernel/random/boot_id",current_boot,sizeof current_boot);
    NEED(memcmp(old_boot,current_boot,sizeof old_boot)!=0);
    const char *path=replace?"/journal/active-replace":"/journal/active-create";
    int fd=open(path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);NEED(fd>=0);
    txn(id,replace?101:81);struct atlas_vfat_new_intent rec;
    static const uint8_t digest[32]={0x31,0x39,0xf5,0xe2,0x8b,0x91,0x80,0x9d,0x6d,0x1d,0xef,0xad,0xc3,0x34,0x2e,0xac,0xf1,0xd9,0xba,0x1c,0x52,0xd9,0x73,0xeb,0x02,0xf5,0x1c,0x22,0xa7,0x91,0x4f,0xf2};
    if(replace){
        static const uint8_t updated[32]={0x33,0xa7,0x22,0xac,0xb1,0xa3,0x0d,0x66,0xc6,0xce,0x53,0x82,0x59,0x9f,0x66,0x97,0x62,0x8c,0x50,0xf4,0x7f,0xbf,0xe1,0x70,0xef,0x32,0xe2,0xb6,0x2a,0x6a,0x92,0xd2};
        struct atlas_vfat_intent old;
        NEED(atlas_vfat_intent_read_guarded(fd,jguard,(void*)path,id,expected,&old)==AVI_INTENT_OK&&
            old.old.size==9000&&old.new_content.size==12000&&!strcmp(old.name,"INTENT.BIN")&&
            !memcmp(old.old.digest,digest,32)&&!memcmp(old.new_content.digest,updated,32));
    }else{
        NEED(atlas_vfat_new_intent_read_guarded(fd,jguard,(void*)path,id,expected,&rec)==AVI_INTENT_OK&&
            rec.new_content.size==9000&&!strcmp(rec.name,"INTENT.BIN")&&!memcmp(rec.new_content.digest,digest,32));
    }
    struct atlas_vfat_intent_summary summary;
    NEED(atlas_vfat_intent_summary_guarded(fd,jguard,(void*)path,&summary)==AVI_INTENT_OK);
    NEED(summary.profile==(replace?AVI_PROFILE_REPLACE:AVI_PROFILE_CREATE)&&
         !strcmp(summary.name,"INTENT.BIN")&&summary.old_size==(replace?9000u:0u)&&
         summary.new_size==(replace?12000u:9000u));
    printf("GUEST retained intent summary: %s %s old=%u new=%u; outcome unknown, preserve evidence, do not retry\n",
           replace?"replace":"create",summary.name,summary.old_size,summary.new_size);
    NEED(!close(fd)&&!umount2("/journal",0));
    puts("GUEST retained durable original receipt and exact intent after virtual power cut; changed boot, dirty FAT refused, no replay");
}

int main(void){
 if(getpid()!=1){fputs("Refusing to run outside disposable guest PID1.\n",stderr);return 2;}
 setvbuf(stdout,NULL,_IONBF,0);
 NEED(!mount("proc","/proc","proc",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL));
 NEED(!mount("sysfs","/sys","sysfs",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL));
 NEED(!mount("devtmpfs","/dev","devtmpfs",MS_NOSUID,NULL));
 NEED(!mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL));
 #if defined(__arm__)
 mod("virtio_mmio");
#endif
 mod("virtio_blk");mod("nls_cp437");mod("nls_ascii");mod("nls_iso8859-1");mod("nls_utf8");mod("fat");mod("vfat");
 for(unsigned i=0;i<30&&access("/dev/vda",F_OK);++i)usleep(100000);NEED(!access("/dev/vda",F_OK));
 int mode=guest_mode();if(mode==26){guest_attach_target_experiment();shutdown_guest(1);}
 int pre=preflight();
 if(mode==43||mode==47){fixture_powercut_inspect(pre,mode==47);shutdown_guest(1);}
 if((mode>=12&&mode<=14)||mode==18||mode==19){
    NEED(pre==AVFH_CLEAR);
    uint32_t maj,min;uint64_t seq;observed_identity(&maj,&min,&seq);
    char ms[16],ns[16],ss[32];NEED(snprintf(ms,sizeof ms,"%u",maj)>0&&snprintf(ns,sizeof ns,"%u",min)>0&&snprintf(ss,sizeof ss,"%llu",(unsigned long long)seq)>0);
    int pp[2];NEED(!pipe(pp));pid_t child=fork();NEED(child>=0);
    if(!child){
        close(pp[0]);if(dup2(pp[1],1)<0||dup2(pp[1],2)<0)_exit(126);close(pp[1]);
        char *args[]={"/libexec/atlas/media-preflight",mode==18?"--list":mode==19?"--capture-info":mode==13?"--provisional-ro":"--verify-only","vda",ms,ns,ss,"15000",mode==18?"*.BAS":mode==19?"KEEP.TXT":NULL,NULL};
        execv(args[0],args);_exit(126);
    }
    close(pp[1]);char msg[2048];size_t n=0;
    for(;;){NEED(n<sizeof msg-1);ssize_t z=read(pp[0],msg+n,sizeof msg-1-n);NEED(z>=0);if(!z)break;n+=(size_t)z;}
    msg[n]=0;close(pp[0]);int status=0;NEED(waitpid(child,&status,0)==child&&WIFEXITED(status));
    if(mode==12){NEED(WEXITSTATUS(status)==0&&strstr(msg,"Verified read-only filesystem: 1 files, 2 used clusters. No mount or write release."));puts("GUEST packaged ARM CLI verify-only PASS");}
    else if(mode==13){NEED(WEXITSTATUS(status)==0&&strstr(msg,"Verified detached read-only mount and second filesystem check; closed without attachment or write release."));puts("GUEST packaged ARM CLI provisional RO PASS");}
    else if(mode==18){NEED(WEXITSTATUS(status)==0&&strstr(msg,"W1.BAS 9 bytes")&&strstr(msg,"W2.BAS 9 bytes")&&!strstr(msg,"KEEP.TXT")&&strstr(msg,"Matched 2; examined 10; directories 1; unsupported 1; too large 1; recovery artifacts 1"));puts("GUEST packaged ARM CLI wildcard list PASS");}
    else if(mode==19){NEED(WEXITSTATUS(status)==0&&strstr(msg,"Captured 9 bytes; SHA256 0d8da7dc169a0c12f0a6f121b819ca38b055b6e2440830f3453bb6c17d3c3106")&&strstr(msg,"no import or write release"));puts("GUEST packaged ARM CLI capture digest PASS");}
    else {NEED(WEXITSTATUS(status)==5&&strstr(msg,"Filesystem checker detected errors; explicit inspection required, no automatic repair"));puts("GUEST packaged ARM CLI corrupt refused with actionable message");}
    atlas_vfat_preflight *p=NULL;NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
    atlas_vfat_preflight_close(p);shutdown_guest(1);
 }
 if((mode>=5&&mode<=11)||mode==15||mode==16||mode==17||mode==20||mode==21||mode==22||mode==23||mode==24||mode==25||mode==27||mode==28||mode==29||mode==30||mode==31||((mode>=32&&mode<=42)||mode==44||mode==46)){
    NEED(pre==AVFH_CLEAR);
    uint32_t maj,min;uint64_t seq;observed_identity(&maj,&min,&seq);
    atlas_vfat_preflight *p=NULL;NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
    int checker=open(mode==7?"/checker/test-probe":"/checker/fsck.fat",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);NEED(checker>=0);
    #if defined(__arm__)
    uint8_t pin[32]={0xf4,0x43,0x9e,0x6e,0x63,0x75,0x33,0x74,0xa6,0x03,0x20,0xf9,0x4e,0xcc,0x20,0xc1,0x4e,0x88,0x02,0xfa,0x2e,0x95,0x6e,0x5f,0xc8,0x44,0x07,0x53,0x80,0xf4,0x28,0xcb};
#else
    uint8_t pin[32]={0x8f,0x18,0x5d,0x04,0x34,0x5b,0xdb,0x4b,0xc6,0x8d,0x23,0xf8,0x7a,0x6d,0xc6,0x57,0x53,0x01,0xfc,0x89,0xbb,0xf6,0xae,0x4a,0x00,0x47,0x48,0x8c,0x94,0x28,0xec,0x85};
#endif
    if(mode==7){int digestfd=open("/checker/test-probe.sha",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);NEED(digestfd>=0&&read(digestfd,pin,32)==32&&!close(digestfd));}
    struct atlas_vfat_offline_report r;int detail;
    uint8_t wrong[32];memcpy(wrong,pin,32);wrong[0]^=1;
    int rc=atlas_vfat_preflight_offline_check(p,checker,wrong,15000,&detail,&r);
    NEED(rc==AVPF_OFFLINE_REFUSED&&detail==AVO_CHECKER_IDENTITY&&empty_bytes(&r,sizeof r)&&atlas_vfat_preflight_check(p)==AVPF_OFFLINE_REFUSED);
    atlas_vfat_preflight_close(p);p=NULL;NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
    puts("GUEST incorrect checker digest refused");
    if((mode>=8&&mode<=11)||mode==15||mode==16||mode==17||mode==20||mode==21||mode==22||mode==23||mode==24||mode==25||mode==27||mode==28||mode==29||mode==30||mode==31||((mode>=32&&mode<=42)||mode==44||mode==46)){
        if(mode==20||mode==21){
            NEED(guest_reconfigure_experiment(p,checker,pin,mode==21));
            close(checker);shutdown_guest(1);
        }
        atlas_vfat_provisional_ro *ro=NULL;
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
        fixture_hide_readonly=mode==10;fixture_second_checker=mode==11;fixture_check_count=0;
#endif
        rc=atlas_vfat_provisional_ro_open(&p,checker,pin,15000,&ro);
        printf("GUEST provisional RO check code=%d\n",rc);
        if(mode==27||mode==28||mode==29||mode==30||mode==31||((mode>=32&&mode<=42)||mode==44||mode==46)){
            NEED(rc==AVPF_RO_DETACHED&&ro&&!p);
            NEED(!chmod("/",0755)&&!mkdir("/run",0755)&&!mkdir("/run/atlas16",0700)&&!mkdir(ATLAS_VFAT_ATTACH_TARGET_PATH,0700));
            struct statx before,after;
            NEED(!statx(AT_FDCWD,ATLAS_VFAT_ATTACH_TARGET_PATH,AT_SYMLINK_NOFOLLOW,STATX_MNT_ID|STATX_INO,&before));
            int fd=expected_target();atlas_vfat_attach_target *target=NULL;
            NEED(fd>=0&&atlas_vfat_attach_target_open(fd,&target)==AVAT_OK&&!close(fd));
            atlas_vfat_staged_rw *stage=NULL;NEED(atlas_vfat_staged_rw_open(&ro,&stage)==AVST_READY&&stage&&!ro);
            if(mode==29){
                NEED(!rename(ATLAS_VFAT_ATTACH_TARGET_PATH,"/run/atlas16/exchange.old")&&!mkdir(ATLAS_VFAT_ATTACH_TARGET_PATH,0700));
                NEED(atlas_vfat_staged_rw_attach_ro(stage,&target)==AVST_REFUSED&&target);
                NEED(atlas_vfat_attach_target_check(target)==AVAT_CHANGED&&atlas_vfat_staged_rw_check(stage)==AVST_READY);
                NEED(!statx(AT_FDCWD,ATLAS_VFAT_ATTACH_TARGET_PATH,AT_SYMLINK_NOFOLLOW,STATX_MNT_ID,&after)&&after.stx_mnt_id==before.stx_mnt_id);
                NEED(!rmdir(ATLAS_VFAT_ATTACH_TARGET_PATH)&&!rename("/run/atlas16/exchange.old",ATLAS_VFAT_ATTACH_TARGET_PATH));
                atlas_vfat_attach_target_close(target);
                NEED(atlas_vfat_staged_rw_rollback(stage)==AVST_ROLLED_BACK);
                atlas_vfat_staged_rw_close(stage);
                puts("GUEST replaced target refused before move; detached stage explicitly rolled back");
            }else{
            atlas_vfat_attach_target *old_target=target;
            NEED(atlas_vfat_staged_rw_attach_ro(stage,&target)==AVST_ATTACHED_RO&&!target);
            NEED(atlas_vfat_staged_rw_attach_ro(stage,&old_target)==AVST_REFUSED&&old_target);
            NEED(atlas_vfat_staged_rw_check(stage)==AVST_ATTACHED_RO);
            struct statvfs v;NEED(!statvfs(ATLAS_VFAT_ATTACH_TARGET_PATH,&v)&&(v.f_flag&ST_RDONLY)&&(v.f_flag&ST_NODEV)&&(v.f_flag&ST_NOSUID)&&(v.f_flag&ST_NOEXEC));
            NEED(!statx(AT_FDCWD,ATLAS_VFAT_ATTACH_TARGET_PATH,AT_SYMLINK_NOFOLLOW,STATX_MNT_ID|STATX_INO,&after)&&after.stx_mnt_id!=before.stx_mnt_id);
            int f=open("/run/atlas16/exchange/MUSTNOT.TXT",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);NEED(f<0&&errno==EROFS);
            if((mode>=32&&mode<=42)||mode==44||mode==46){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                fixture_direct_count=0;fixture_direct_fail_after=mode==35?5:0;
#endif
                int enabled=atlas_vfat_staged_rw_enable(stage);
                if(mode==35){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                    NEED(enabled==AVST_UNCERTAIN&&fixture_direct_count==5);fixture_direct_fail_after=0;
                    NEED(!statvfs(ATLAS_VFAT_ATTACH_TARGET_PATH,&v)&&!(v.f_flag&ST_RDONLY));
                    NEED(atlas_vfat_staged_rw_create(stage,"NEVER.TXT","x",1).code==AVX_LOST);
                    NEED(atlas_vfat_staged_rw_finish(stage)==AVST_UNCERTAIN);
                    atlas_vfat_staged_rw_close(stage);NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                    puts("GUEST direct witness failure after RW enable fenced before any writer");
#else
                    NEED(0);
#endif
                }else{
                    NEED(enabled==AVST_ENABLED&&atlas_vfat_staged_rw_check(stage)==AVST_ENABLED);
                    NEED(atlas_vfat_staged_rw_enable(stage)==AVST_REFUSED&&atlas_vfat_staged_rw_rollback(stage)==AVST_REFUSED);
                    NEED(!statvfs(ATLAS_VFAT_ATTACH_TARGET_PATH,&v)&&!(v.f_flag&ST_RDONLY)&&(v.f_flag&ST_NODEV)&&(v.f_flag&ST_NOSUID)&&(v.f_flag&ST_NOEXEC));
                    struct atlas_vfat_exchange_entry files[AVX_MAX_FILES];size_t count=0;
                    NEED(atlas_vfat_staged_rw_list(stage,files,AVX_MAX_FILES,&count).code==AVX_OK);
                    if(mode==46)NEED(count==2&&!strcmp(files[0].name,"INTENT.BIN")&&!strcmp(files[1].name,"KEEP.TXT"));
                    else NEED(count==1&&!strcmp(files[0].name,"KEEP.TXT"));
                    unsigned char data[9000],replacement[12000],back[12000];size_t bytes=0;
                    for(size_t i=0;i<sizeof data;i++)data[i]=(unsigned char)(i*17u+9u);
                    for(size_t i=0;i<sizeof replacement;i++)replacement[i]=(unsigned char)(i*29u+3u);
                    if(mode>=40){
                        /* Independent comparison of canonical same-boot
                         * receipt; test-only observer, no writer through it. */
                        atlas_vfat_mount *ind=NULL;atlas_vfat_volume_receipt *legacy=NULL;
                        NEED(atlas_vfat_mount_open(ATLAS_VFAT_ATTACH_TARGET_PATH,after.stx_mnt_id,maj,min,&ind)==AVM_OK);
                        NEED(atlas_vfat_volume_receipt_open(ind,&legacy)==AVDS_PRESENT);
                        int external=atlas_vfat_mount_dup_fd(ind);uint8_t expected[32];
                        NEED(external>=0&&!atlas_vfat_volume_receipt_observe(legacy,external,expected));
                        if(mode==42||mode==44||mode==46){
                            fixture_persistent_journal(0);char boot[37];fixture_exact_read("/proc/sys/kernel/random/boot_id",boot,sizeof boot);
                            fixture_exact_write("/journal/EXPECTED.BIN",expected,sizeof expected);
                            fixture_exact_write("/journal/BOOT.ID",boot,sizeof boot);
                            int root=open("/journal",O_RDONLY|O_DIRECTORY|O_CLOEXEC);NEED(root>=0&&!fsync(root)&&!syncfs(root)&&!close(root));
                        }
                        const char *j1="/journal/active-create",*j2="/journal/active-replace";
                        int fd1=journal(j1);uint8_t t1[16],t2[16];txn(t1,81);txn(t2,101);
                        struct atlas_vfat_intent_create_result c;struct atlas_vfat_intent_replace_result rr;
                        struct atlas_vfat_new_intent rec;
                        NEED(atlas_vfat_staged_rw_intent_create(stage,"INTENT.BIN",data,sizeof data,external,jguard,(void*)ATLAS_VFAT_ATTACH_TARGET_PATH,t1,&c)==AVX_INVALID&&!c.intent_persisted);
                        NEED(!close(external));atlas_vfat_volume_receipt_close(legacy);atlas_vfat_mount_close(ind);
                        if(mode==42||mode==44||mode==46){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                            struct stat js;NEED(!fstat(fd1,&js));fixture_intent_dev=js.st_dev;fixture_intent_ino=js.st_ino;fixture_cut_after_intent=mode==42;fixture_cut_after_publish=mode==44;
                            if(mode==46){
                                int fd2=journal(j2);fixture_cut_after_backup=1;
                                (void)atlas_vfat_staged_rw_intent_replace(stage,"INTENT.BIN",data,sizeof data,replacement,sizeof replacement,fd2,jguard,(void*)j2,t2,&rr);
                            }else (void)atlas_vfat_staged_rw_intent_create(stage,"INTENT.BIN",data,sizeof data,fd1,jguard,(void*)j1,t1,&c);
                            NEED(0); /* host must cut the VM at the durable intent marker */
#else
                            NEED(0);
#endif
                        }else if(mode==41){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                            struct stat js;NEED(!fstat(fd1,&js));fixture_intent_dev=js.st_dev;fixture_intent_ino=js.st_ino;
                            fixture_alias_after_intent=1;fixture_alias_mounted=0;
                            int z=atlas_vfat_staged_rw_intent_create(stage,"INTENT.BIN",data,sizeof data,fd1,jguard,(void*)j1,t1,&c);
                            NEED(z!=AVX_OK&&c.intent_persisted&&!c.creation_started&&fixture_alias_mounted);
                            NEED(atlas_vfat_new_intent_read_guarded(fd1,jguard,(void*)j1,t1,expected,&rec)==AVI_INTENT_OK&&rec.new_content.size==sizeof data);
                            NEED(!umount2("/volume",0)&&atlas_vfat_staged_rw_check(stage)==AVST_UNCERTAIN);
                            NEED(atlas_vfat_staged_rw_intent_create(stage,"INTENT.BIN",data,sizeof data,fd1,jguard,(void*)j1,t1,&c)==AVX_LOST);
                            NEED(atlas_vfat_staged_rw_finish(stage)==AVST_UNCERTAIN);
                            atlas_vfat_staged_rw_close(stage);NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                            puts("GUEST durable intent retained on original-scope alias before external publish; no mutation or replay");
#else
                            NEED(0);
#endif
                        }else{
                            NEED(atlas_vfat_staged_rw_intent_create(stage,"INTENT.BIN",data,sizeof data,fd1,jguard,(void*)j1,t1,&c)==AVX_OK&&c.intent_persisted&&c.creation_started&&c.intent_code==AVI_INTENT_OK);
                            NEED(atlas_vfat_new_intent_read_guarded(fd1,jguard,(void*)j1,t1,expected,&rec)==AVI_INTENT_OK&&rec.new_content.size==sizeof data);
                            int fd2=journal(j2);
                            NEED(atlas_vfat_staged_rw_intent_replace(stage,"INTENT.BIN",data,sizeof data,replacement,sizeof replacement,fd2,jguard,(void*)j2,t2,&rr)==AVX_OK&&rr.intent_persisted&&rr.replacement_started&&rr.intent_code==AVI_INTENT_OK);
                            struct atlas_vfat_intent old;
                            NEED(atlas_vfat_intent_read_guarded(fd2,jguard,(void*)j2,t2,expected,&old)==AVI_INTENT_OK&&old.old.size==sizeof data&&old.new_content.size==sizeof replacement);
                            NEED(!memcmp(old.old.digest,rec.new_content.digest,32)&&!memcmp(rec.volume_receipt,old.volume_receipt,32));
                            NEED(atlas_vfat_staged_rw_read(stage,"INTENT.BIN",back,sizeof back,&bytes).code==AVX_OK&&bytes==sizeof replacement&&!memcmp(back,replacement,bytes));
                            NEED(atlas_vfat_staged_rw_finish(stage)==AVST_UNMOUNTED_WRITES);
                            atlas_vfat_staged_rw_close(stage);close(fd2);
                            puts("GUEST durable create replace intent uses original pre-mount receipt; independent receipt and readback agree");
                        }
                        close(fd1);
                    }else if(mode==36){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                        memset(files,0xa5,sizeof files);count=99;fixture_direct_count=0;fixture_direct_fail_after=5;
                        NEED(atlas_vfat_staged_rw_list(stage,files,AVX_MAX_FILES,&count).code==AVX_LOST&&count==0&&fixture_direct_count==5);
                        fixture_direct_fail_after=0;
                        for(size_t i=0;i<sizeof files;i++)NEED(((unsigned char*)files)[i]==0xa5);
                        NEED(atlas_vfat_staged_rw_finish(stage)==AVST_UNCERTAIN);atlas_vfat_staged_rw_close(stage);
                        NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                        puts("GUEST post-list direct witness fault withheld all directory output");
#else
                        NEED(0);
#endif
                    }else if(mode==37){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                        memset(back,0xa5,sizeof back);bytes=99;fixture_alias_after_read=1;fixture_alias_mounted=0;
                        NEED(atlas_vfat_staged_rw_read(stage,"KEEP.TXT",back,sizeof back,&bytes).code==AVX_LOST&&bytes==0&&fixture_alias_mounted);
                        for(size_t i=0;i<sizeof back;i++)NEED(back[i]==0xa5);
                        NEED(!umount2("/volume",0)&&atlas_vfat_staged_rw_finish(stage)==AVST_UNCERTAIN);
                        atlas_vfat_staged_rw_close(stage);NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                        puts("GUEST read-boundary alias defeated base mount-only evidence; output withheld");
#else
                        NEED(0);
#endif
                    }else if(mode==38){
                        NEED(atlas_vfat_staged_rw_create(stage,"BUSY.BIN",data,sizeof data).code==AVX_OK);
                        int held=open(ATLAS_VFAT_ATTACH_TARGET_PATH,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);NEED(held>=0);
                        NEED(atlas_vfat_staged_rw_finish(stage)==AVST_UNCERTAIN);
                        NEED(!close(held)&&atlas_vfat_staged_rw_finish(stage)==AVST_UNCERTAIN);
                        atlas_vfat_staged_rw_close(stage);NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                        puts("GUEST writer drain ordinary unmount busy; no replay or automatic second attempt");
                    }else if(mode==39){
                        unsigned char *max=malloc(AVX_MAX_FILE),*copy=malloc(AVX_MAX_FILE);NEED(max&&copy);
                        for(size_t i=0;i<AVX_MAX_FILE;i++)max[i]=(unsigned char)(i*11u+5u);
                        NEED(atlas_vfat_staged_rw_create(stage,"MAX.BIN",max,AVX_MAX_FILE).code==AVX_OK);
                        NEED(atlas_vfat_staged_rw_read(stage,"MAX.BIN",copy,AVX_MAX_FILE,&bytes).code==AVX_OK&&bytes==AVX_MAX_FILE&&!memcmp(max,copy,bytes));
                        NEED(atlas_vfat_staged_rw_read(stage,"MAX.BIN",copy,AVX_MAX_FILE+1u,&bytes).code==AVX_INVALID&&bytes==0);
                        NEED(atlas_vfat_staged_rw_finish(stage)==AVST_UNMOUNTED_WRITES);
                        atlas_vfat_staged_rw_close(stage);free(max);free(copy);
                        puts("GUEST full bounded 4 MiB writer and readback passed without exceeding cap");
                    }else if(mode==33){
                        NEED(!mount(ATLAS_VFAT_ATTACH_TARGET_PATH,"/volume",NULL,MS_BIND,NULL));
                        NEED(atlas_vfat_staged_rw_create(stage,"NEVER.TXT",data,sizeof data).code==AVX_LOST);
                        NEED(!umount2("/volume",0)&&atlas_vfat_staged_rw_finish(stage)==AVST_UNCERTAIN);
                        NEED(atlas_vfat_staged_rw_create(stage,"NEVER.TXT",data,sizeof data).code==AVX_LOST);
                        atlas_vfat_staged_rw_close(stage);NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                        puts("GUEST active original disk scope alias fenced before write and remained fenced");
                    }else if(mode==34){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                        fixture_alias_after_sync=1;fixture_alias_mounted=0;
                        struct atlas_vfat_exchange_result z=atlas_vfat_staged_rw_create(stage,"AMBIG.BIN",data,sizeof data);
                        NEED(z.code==AVX_UNKNOWN&&fixture_alias_mounted&&atlas_vfat_staged_rw_check(stage)==AVST_UNCERTAIN);
                        NEED(!umount2("/volume",0)&&atlas_vfat_staged_rw_finish(stage)==AVST_UNCERTAIN);
                        NEED(atlas_vfat_staged_rw_create(stage,"AMBIG.BIN",data,sizeof data).code==AVX_LOST);
                        atlas_vfat_staged_rw_close(stage);NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                        puts("GUEST after-publication alias detected by bound guard; outcome unknown and no automatic retry");
#else
                        NEED(0);
#endif
                    }else{
                        NEED(atlas_vfat_staged_rw_create(stage,"NEW.BIN",data,sizeof data).code==AVX_OK);
                        NEED(atlas_vfat_staged_rw_read(stage,"NEW.BIN",back,sizeof back,&bytes).code==AVX_OK&&bytes==sizeof data&&!memcmp(back,data,bytes));
                        NEED(atlas_vfat_staged_rw_replace(stage,"NEW.BIN",data,sizeof data,replacement,sizeof replacement).code==AVX_OK);
                        NEED(atlas_vfat_staged_rw_read(stage,"NEW.BIN",back,sizeof back,&bytes).code==AVX_OK&&bytes==sizeof replacement&&!memcmp(back,replacement,bytes));
                        NEED(atlas_vfat_staged_rw_read(stage,"KEEP.TXT",back,sizeof back,&bytes).code==AVX_OK&&bytes==9&&!memcmp(back,"preserved",9));
                        NEED(atlas_vfat_staged_rw_finish(stage)==AVST_UNMOUNTED_WRITES&&atlas_vfat_staged_rw_check(stage)==AVST_UNMOUNTED_WRITES);
                        NEED(atlas_vfat_staged_rw_finish(stage)==AVST_UNMOUNTED_WRITES);
                        NEED(atlas_vfat_staged_rw_create(stage,"NEVER.TXT",data,sizeof data).code==AVX_LOST);
                        atlas_vfat_staged_rw_close(stage);
                        puts("GUEST bounded active writer create replace readback original scope and ordinary finish verified");
                    }
                }
            }else if(mode==31){
                NEED(!rename("/run/atlas16","/run/atlas16.moved")&&!mkdir("/run/atlas16",0700)&&!mkdir(ATLAS_VFAT_ATTACH_TARGET_PATH,0700));
                NEED(atlas_vfat_staged_rw_check(stage)==AVST_UNCERTAIN);
                NEED(!rmdir(ATLAS_VFAT_ATTACH_TARGET_PATH)&&!rmdir("/run/atlas16")&&!rename("/run/atlas16.moved","/run/atlas16"));
                NEED(atlas_vfat_staged_rw_rollback(stage)==AVST_UNCERTAIN);
                NEED(!statx(AT_FDCWD,ATLAS_VFAT_ATTACH_TARGET_PATH,AT_SYMLINK_NOFOLLOW,STATX_MNT_ID,&after)&&after.stx_mnt_id!=before.stx_mnt_id);
                atlas_vfat_staged_rw_close(stage);NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                puts("GUEST attached ancestor relocated; sticky fence survived path restoration");
            }else if(mode==30){
                int held=open(ATLAS_VFAT_ATTACH_TARGET_PATH,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);NEED(held>=0);
                NEED(atlas_vfat_staged_rw_rollback(stage)==AVST_UNCERTAIN);
                NEED(!statx(AT_FDCWD,ATLAS_VFAT_ATTACH_TARGET_PATH,AT_SYMLINK_NOFOLLOW,STATX_MNT_ID,&after)&&after.stx_mnt_id!=before.stx_mnt_id);
                NEED(!close(held)&&atlas_vfat_staged_rw_check(stage)==AVST_UNCERTAIN&&atlas_vfat_staged_rw_rollback(stage)==AVST_UNCERTAIN);
                atlas_vfat_staged_rw_close(stage);
                NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                puts("GUEST ordinary unmount busy; opaque attached candidate fenced without retry");
            }else if(mode==28){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                fixture_hide_readonly=1;NEED(atlas_vfat_staged_rw_check(stage)==AVST_UNCERTAIN);fixture_hide_readonly=0;
                NEED(atlas_vfat_staged_rw_rollback(stage)==AVST_UNCERTAIN);
                NEED(!statx(AT_FDCWD,ATLAS_VFAT_ATTACH_TARGET_PATH,AT_SYMLINK_NOFOLLOW,STATX_MNT_ID,&after)&&after.stx_mnt_id!=before.stx_mnt_id);
                atlas_vfat_staged_rw_close(stage);
                /* Deliberate cleanup by the disposable fixture, never an
                 * automatic action of the failed candidate. */
                NEED(!umount2(ATLAS_VFAT_ATTACH_TARGET_PATH,0));
                puts("GUEST attached RO scope loss fenced; no automatic unmount");
#else
                NEED(0);
#endif
            }else{
                NEED(atlas_vfat_staged_rw_rollback(stage)==AVST_UNMOUNTED_ROLLBACK&&atlas_vfat_staged_rw_check(stage)==AVST_UNMOUNTED_ROLLBACK);
                NEED(atlas_vfat_staged_rw_rollback(stage)==AVST_UNMOUNTED_ROLLBACK);
                atlas_vfat_staged_rw_close(stage);
                puts("GUEST opaque attached RO exact target, no data write, explicit ordinary rollback verified");
            }
            }
            NEED(!statx(AT_FDCWD,ATLAS_VFAT_ATTACH_TARGET_PATH,AT_SYMLINK_NOFOLLOW,STATX_MNT_ID|STATX_INO,&after)&&after.stx_mnt_id==before.stx_mnt_id&&after.stx_ino==before.stx_ino);
            NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
            NEED(atlas_vfat_preflight_offline_check(p,checker,pin,15000,&detail,&r)==AVPF_HELD_SCOPE_ONLY);
            atlas_vfat_preflight_close(p);p=NULL;
        }else if(mode>=22&&mode<=25){
            NEED(rc==AVPF_RO_DETACHED&&ro&&!p);
            atlas_vfat_provisional_ro *alias=ro;
            atlas_vfat_staged_rw *stage=NULL;
            NEED(atlas_vfat_staged_rw_open(NULL,&stage)==AVST_INVALID&&!stage);
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
            fixture_direct_count=0;fixture_direct_fail_after=mode==23?5:mode==24?1:0;
#endif
            int staged=atlas_vfat_staged_rw_open(&ro,&stage);
            NEED(stage&&!ro);
            char data[9];size_t got=99;memset(data,0xa5,sizeof data);
            NEED(atlas_vfat_provisional_ro_read(alias,"KEEP.TXT",0,data,sizeof data,&got)==AVRR_SCOPE_LOST&&got==0&&empty_bytes(data,sizeof data));
            if(mode==24){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                NEED(staged==AVST_REFUSED&&fixture_direct_count==1);
                fixture_direct_fail_after=0;
                NEED(atlas_vfat_staged_rw_check(stage)==AVST_REFUSED&&atlas_vfat_staged_rw_rollback(stage)==AVST_REFUSED);
                int raw=open("/dev/vda",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);uint8_t boot[512];
                NEED(raw>=0&&pread(raw,boot,sizeof boot,0)==sizeof boot&&boot[65]==0&&!close(raw));
                puts("GUEST opaque staged RW baseline direct-read failure refused before reconfigure");
#else
                NEED(0);
#endif
            }else if(mode==25){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                NEED(staged==AVST_READY);
                fixture_hide_readonly=1;
                NEED(atlas_vfat_staged_rw_check(stage)==AVST_UNCERTAIN);
                fixture_hide_readonly=0;
                NEED(atlas_vfat_staged_rw_check(stage)==AVST_UNCERTAIN&&atlas_vfat_staged_rw_rollback(stage)==AVST_UNCERTAIN);
                int raw=open("/dev/vda",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);uint8_t boot[512];
                NEED(raw>=0&&pread(raw,boot,sizeof boot,0)==sizeof boot&&boot[65]==1&&!close(raw));
                puts("GUEST opaque staged RW scope loss fenced; dirty state not automatically cleared");
#else
                NEED(0);
#endif
            }else if(mode==23){
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
                NEED(staged==AVST_UNCERTAIN&&fixture_direct_count==5);
                fixture_direct_fail_after=0;
                NEED(atlas_vfat_staged_rw_check(stage)==AVST_UNCERTAIN&&atlas_vfat_staged_rw_rollback(stage)==AVST_UNCERTAIN);
                int raw=open("/dev/vda",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);uint8_t boot[512];
                NEED(raw>=0&&pread(raw,boot,sizeof boot,0)==sizeof boot&&boot[65]==1&&!close(raw));
                puts("GUEST opaque staged RW consumed RO; post-reconfigure direct-read fault remains uncertain");
#else
                NEED(0);
#endif
            }else{
                NEED(staged==AVST_READY&&atlas_vfat_staged_rw_check(stage)==AVST_READY);
                NEED(atlas_vfat_staged_rw_rollback(stage)==AVST_ROLLED_BACK&&atlas_vfat_staged_rw_check(stage)==AVST_ROLLED_BACK);
                NEED(atlas_vfat_staged_rw_rollback(stage)==AVST_ROLLED_BACK);
                puts("GUEST opaque staged RW consumed RO; explicit clean rollback verified");
            }
            atlas_vfat_staged_rw_close(stage);
            NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
            NEED(atlas_vfat_preflight_offline_check(p,checker,pin,15000,&detail,&r)==AVPF_HELD_SCOPE_ONLY);
            atlas_vfat_preflight_close(p);p=NULL;
        }else if(mode==17){
            NEED(rc==AVPF_RO_DETACHED&&ro&&!p);
            struct atlas_vfat_ro_entry entries[ATLAS_VFAT_RO_DIR_MAX];
            struct atlas_vfat_ro_dir_report report;
            NEED(atlas_vfat_provisional_ro_list(ro,NULL,entries,ATLAS_VFAT_RO_DIR_MAX,&report)==AVRR_OK);
            NEED(report.examined==10&&report.matched==6&&report.directories==1&&report.unsupported==1&&report.too_large==1&&report.recovery_artifacts==1);
            const char *names[]={"KEEP.TXT","TEST1.C","TEST12.C","W1.BAS","W2.BAS","WEXTLESS"};
            for(unsigned i=0;i<6;++i)NEED(!strcmp(entries[i].name,names[i])&&entries[i].size==9);
            NEED(atlas_vfat_provisional_ro_list(ro,"*.bas",entries,ATLAS_VFAT_RO_DIR_MAX,&report)==AVRR_OK&&report.matched==2&&!strcmp(entries[0].name,"W1.BAS")&&!strcmp(entries[1].name,"W2.BAS"));
            NEED(atlas_vfat_provisional_ro_list(ro,"w*.*",entries,ATLAS_VFAT_RO_DIR_MAX,&report)==AVRR_OK&&report.matched==3&&!strcmp(entries[2].name,"WEXTLESS"));
            NEED(atlas_vfat_provisional_ro_list(ro,"TEST?.C",entries,ATLAS_VFAT_RO_DIR_MAX,&report)==AVRR_OK&&report.matched==1&&!strcmp(entries[0].name,"TEST1.C"));
            NEED(atlas_vfat_provisional_ro_list(ro,"*.*",entries,ATLAS_VFAT_RO_DIR_MAX,&report)==AVRR_OK&&report.matched==6);
            NEED(atlas_vfat_provisional_ro_list(ro,"NOPE*",entries,ATLAS_VFAT_RO_DIR_MAX,&report)==AVRR_OK&&report.matched==0);
            memset(entries,0xa5,sizeof entries);memset(&report,0xa5,sizeof report);
            NEED(atlas_vfat_provisional_ro_list(ro,"*.BAS",entries,1,&report)==AVRR_LIMIT&&empty_bytes(&report,sizeof report)&&((unsigned char*)entries)[0]==0xa5);
            NEED(atlas_vfat_provisional_ro_list(ro,"../*",entries,ATLAS_VFAT_RO_DIR_MAX,&report)==AVRR_INVALID&&empty_bytes(&report,sizeof report)&&((unsigned char*)entries)[0]==0xa5);
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
            fixture_ro_checks=0;fixture_ro_fail_after=2;
            NEED(atlas_vfat_provisional_ro_list(ro,NULL,entries,ATLAS_VFAT_RO_DIR_MAX,&report)==AVRR_SCOPE_LOST&&empty_bytes(&report,sizeof report)&&((unsigned char*)entries)[0]==0xa5);
            fixture_ro_fail_after=0;
            NEED(atlas_vfat_provisional_ro_list(ro,NULL,entries,ATLAS_VFAT_RO_DIR_MAX,&report)==AVRR_SCOPE_LOST);
#endif
            atlas_vfat_provisional_ro_close(ro);
            NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
            atlas_vfat_preflight_close(p);p=NULL;
            puts("GUEST detached FAT32 root catalog and DOS masks PASS");
        }else if(mode==16){
#ifdef ATLAS_NATIVE_IMPORT_FIXTURE
            NEED(rc==AVPF_RO_DETACHED&&ro&&!p);
            NEED(guest_native_import(ro));
            atlas_vfat_provisional_ro_close(ro);
            NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
            atlas_vfat_preflight_close(p);p=NULL;
            puts("GUEST FAT32 to AtlasFS durable import and independent image digest PASS");
#else
            NEED(0);
#endif
        }else if(mode==15){
            NEED(rc==AVPF_RO_DETACHED&&ro&&!p);
            uint8_t *data=malloc(ATLAS_VFAT_RO_CAPTURE_MAX);NEED(data);
            uint8_t hash[32],want_big[32]={0x2b,0x07,0x81,0x10,0x57,0xdf,0x88,0x70,0x86,0xf0,0x6a,0x67,0xed,0xc6,0xeb,0xf9,0x11,0xde,0x8b,0x67,0x41,0x15,0x6e,0x7a,0x2e,0xb1,0x41,0x6a,0x4b,0x8b,0x1b,0x2e},want_empty[32]={0xe3,0xb0,0xc4,0x42,0x98,0xfc,0x1c,0x14,0x9a,0xfb,0xf4,0xc8,0x99,0x6f,0xb9,0x24,0x27,0xae,0x41,0xe4,0x64,0x9b,0x93,0x4c,0xa4,0x95,0x99,0x1b,0x78,0x52,0xb8,0x55},want_small[32]={0x0d,0x8d,0xa7,0xdc,0x16,0x9a,0x0c,0x12,0xf0,0xa6,0xf1,0x21,0xb8,0x19,0xca,0x38,0xb0,0x55,0xb6,0xe2,0x44,0x08,0x30,0xf3,0x45,0x3b,0xb6,0xc1,0x7d,0x3c,0x31,0x06};
            size_t got=99;
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
            fixture_ro_checks=0;fixture_ro_counting=1;
#endif
            NEED(atlas_vfat_provisional_ro_capture(ro,"BIG.BIN",want_big,data,ATLAS_VFAT_RO_CAPTURE_MAX,&got,hash)==AVRR_OK&&got==ATLAS_VFAT_RO_CAPTURE_MAX&&!memcmp(hash,want_big,32));
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
            fixture_ro_counting=0;NEED(fixture_ro_checks==130);
            printf("GUEST capture 4MiB scope witness calls=%d, 64KiB batches=64\n",fixture_ro_checks);
#endif

            for(size_t i=0;i<got;++i)NEED(data[i]==(uint8_t)i);
            NEED(atlas_vfat_provisional_ro_capture(ro,"EMPTY.BIN",want_empty,NULL,0,&got,hash)==AVRR_OK&&got==0&&!memcmp(hash,want_empty,32));
            memcpy(hash,want_small,32);
            NEED(atlas_vfat_provisional_ro_capture(ro,"KEEP.TXT",hash,data,9,&got,hash)==AVRR_OK&&got==9&&!memcmp(data,"preserved",9)&&!memcmp(hash,want_small,32));
            memset(data,0xa5,ATLAS_VFAT_RO_CAPTURE_MAX);
            NEED(atlas_vfat_provisional_ro_capture(ro,"KEEP.TXT",want_big,data,9,&got,hash)==AVRR_DIGEST&&got==0&&empty_bytes(hash,32));
            NEED(atlas_vfat_provisional_ro_capture(ro,"BIG.BIN",NULL,data,511,&got,hash)==AVRR_LIMIT&&got==0&&empty_bytes(hash,32));
            NEED(atlas_vfat_provisional_ro_capture(ro,"OVER.BIN",NULL,data,ATLAS_VFAT_RO_CAPTURE_MAX,&got,hash)==AVRR_LIMIT&&got==0&&empty_bytes(hash,32));
            NEED(atlas_vfat_provisional_ro_capture(ro,"DIRECTORY",NULL,data,9,&got,hash)==AVRR_NOT_REGULAR&&got==0&&empty_bytes(hash,32));
            NEED(atlas_vfat_provisional_ro_capture(ro,"MISSING",NULL,data,9,&got,hash)==AVRR_NOT_FOUND&&got==0&&empty_bytes(hash,32));
            NEED(atlas_vfat_provisional_ro_capture(ro,"../KEEP.TXT",NULL,data,9,&got,hash)==AVRR_INVALID&&got==0&&empty_bytes(hash,32));
            for(size_t i=0;i<ATLAS_VFAT_RO_CAPTURE_MAX;++i)NEED(data[i]==0xa5);
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
            fixture_ro_checks=0;fixture_ro_fail_after=4;
            NEED(atlas_vfat_provisional_ro_capture(ro,"BIG.BIN",want_big,data,ATLAS_VFAT_RO_CAPTURE_MAX,&got,hash)==AVRR_SCOPE_LOST&&got==0&&empty_bytes(hash,32));
            fixture_ro_fail_after=0;NEED(fixture_ro_checks>=4);
            for(size_t i=0;i<ATLAS_VFAT_RO_CAPTURE_MAX;++i)NEED(data[i]==0xa5);
            NEED(atlas_vfat_provisional_ro_capture(ro,"KEEP.TXT",NULL,data,9,&got,hash)==AVRR_SCOPE_LOST);
#endif
            free(data);atlas_vfat_provisional_ro_close(ro);
            NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
            atlas_vfat_preflight_close(p);p=NULL;
            puts("GUEST detached FAT32 import capture 4MiB and failures PASS");
        }else if(mode==8){
            NEED(rc==AVPF_RO_DETACHED&&ro&&!p);
            NEED(atlas_vfat_provisional_ro_check(ro)==AVPF_RO_DETACHED);
            int other=open("/dev/vda",O_RDONLY|O_EXCL|O_CLOEXEC);NEED(other<0&&errno==EBUSY);
            NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_BUSY&&!p);
            unsigned char block[ATLAS_VFAT_RO_READ_MAX];size_t got=99;
            NEED(atlas_vfat_provisional_ro_read(ro,"KEEP.TXT",0,block,sizeof block,&got)==AVRR_OK&&got==9&&!memcmp(block,"preserved",9)&&empty_bytes(block+got,sizeof block-got));
            NEED(atlas_vfat_provisional_ro_read(ro,"keep.txt",3,block,4,&got)==AVRR_OK&&got==4&&!memcmp(block,"serv",4));
            NEED(atlas_vfat_provisional_ro_read(ro,"KEEP.TXT",9,block,sizeof block,&got)==AVRR_OK&&got==0&&empty_bytes(block,sizeof block));
            NEED(atlas_vfat_provisional_ro_read(ro,"KEEP.TXT",UINT64_C(1)<<40,block,sizeof block,&got)==AVRR_OK&&got==0);
            NEED(atlas_vfat_provisional_ro_read(ro,"MISSING.TXT",0,block,sizeof block,&got)==AVRR_NOT_FOUND&&got==0&&empty_bytes(block,sizeof block));
            const char *invalid[]={"../KEEP.TXT","/KEEP.TXT",".","a/b","a\\b","","file:foo"};
            for(unsigned i=0;i<sizeof invalid/sizeof invalid[0];++i){
                memset(block,0xa5,sizeof block);
                NEED(atlas_vfat_provisional_ro_read(ro,invalid[i],0,block,sizeof block,&got)==AVRR_INVALID&&got==0&&empty_bytes(block,sizeof block));
            }
            NEED(atlas_vfat_provisional_ro_read(ro,"KEEP.TXT",UINT64_MAX,block,sizeof block,&got)==AVRR_INVALID&&got==0);
            NEED(atlas_vfat_provisional_ro_read(ro,"DIRECTORY",0,block,sizeof block,&got)==AVRR_NOT_REGULAR&&got==0&&empty_bytes(block,sizeof block));
            for(unsigned offset=0;offset<=1024;offset+=512){
                NEED(atlas_vfat_provisional_ro_read(ro,"FULL.BIN",offset,block,sizeof block,&got)==AVRR_OK&&got==(offset==1024?1:512));
                for(unsigned j=0;j<got;++j)NEED(block[j]==(unsigned char)((offset+j)*37+11));
                NEED(empty_bytes(block+got,sizeof block-got));
            }
            NEED(atlas_vfat_provisional_ro_read(ro,"FULL.BIN",510,block,512,&got)==AVRR_OK&&got==512);
            for(unsigned j=0;j<got;++j)NEED(block[j]==(unsigned char)((510+j)*37+11));

            NEED(atlas_vfat_provisional_ro_check(ro)==AVPF_RO_DETACHED);
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
            fixture_hide_readonly=1;memset(block,0xa5,sizeof block);
            NEED(atlas_vfat_provisional_ro_read(ro,"KEEP.TXT",0,block,sizeof block,&got)==AVRR_SCOPE_LOST&&got==0&&empty_bytes(block,sizeof block));
            fixture_hide_readonly=0;
            NEED(atlas_vfat_provisional_ro_read(ro,"KEEP.TXT",0,block,sizeof block,&got)==AVRR_SCOPE_LOST&&got==0);
#endif
            puts("GUEST read-only detached file bytes, EOF, invalid names and sticky loss verified");
            atlas_vfat_provisional_ro_close(ro);
            NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
            NEED(atlas_vfat_preflight_check(p)==AVPF_HELD_SCOPE_ONLY);
            atlas_vfat_preflight_close(p);p=NULL;
            puts("GUEST detached read-only mount verified and closed; no namespace attachment");
        }else if(mode==9){
            NEED(rc==AVPF_OFFLINE_REFUSED&&!ro&&p);
            NEED(atlas_vfat_preflight_check(p)==AVPF_OFFLINE_REFUSED);atlas_vfat_preflight_close(p);p=NULL;
            puts("GUEST corrupt volume refused before detached RO mount");
        }else{
#ifdef ATLAS_PROVISIONAL_RO_FAULT_FIXTURE
            NEED(rc==AVPF_TRANSITION_REFUSED&&!ro&&!p);
            if(mode==11)NEED(fixture_check_count==2);
            fixture_hide_readonly=fixture_second_checker=0;
            NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
            atlas_vfat_preflight_close(p);p=NULL;
            puts(mode==10?"GUEST missing RO witness fenced and detached mount closed":"GUEST second checker refusal fenced and detached mount closed");
#else
            NEED(0);
#endif
        }
        close(checker);shutdown_guest(1);
    }
    rc=atlas_vfat_preflight_offline_check(p,checker,pin,15000,&detail,&r);
    printf("GUEST offline checker status=%d detail=%d files=%u used=%u\n",rc,detail,r.files,r.used_clusters);
    if(mode==5||mode==7){NEED(rc==AVPF_HELD_SCOPE_ONLY&&detail==AVO_CLEAR_SCOPE_ONLY&&r.files==1&&r.used_clusters==2);puts(mode==7?"GUEST sandbox forbidden syscalls refused; no FAT mount":"GUEST offline clean check PASS; no FAT mount");}
    else {NEED(rc==AVPF_OFFLINE_REFUSED&&(detail==AVO_CHECK_REFUSED||detail==AVO_OUTPUT_REFUSED)&&empty_bytes(&r,sizeof r));NEED(atlas_vfat_preflight_check(p)==AVPF_OFFLINE_REFUSED);puts("GUEST clear headers but corrupt FAT refused; no FAT mount");}
    close(checker);atlas_vfat_preflight_close(p);p=NULL;
    if(mode==7){
        const char *names[]={"/checker/test-timeout","/checker/test-overflow"};
        const int want[]={AVO_TIMEOUT,AVO_OUTPUT_REFUSED};
        for(unsigned i=0;i<2;++i){
            char sha[64];NEED(snprintf(sha,sizeof sha,"%s.sha",names[i])>0);
            int df=open(sha,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);NEED(df>=0&&read(df,pin,32)==32&&!close(df));
            checker=open(names[i],O_RDONLY|O_CLOEXEC|O_NOFOLLOW);NEED(checker>=0);
            NEED(atlas_vfat_preflight_open("vda",maj,min,seq,&p)==AVPF_HELD_SCOPE_ONLY);
            rc=atlas_vfat_preflight_offline_check(p,checker,pin,i?15000:250,&detail,&r);
            printf("GUEST offline bounded failure detail=%d\n",detail);
            NEED(rc==AVPF_OFFLINE_REFUSED&&detail==want[i]&&empty_bytes(&r,sizeof r)&&atlas_vfat_preflight_check(p)==AVPF_OFFLINE_REFUSED);
            close(checker);atlas_vfat_preflight_close(p);p=NULL;
        }
    }
    shutdown_guest(1);
 }
 if(mode==4){
    NEED(pre==AVFH_DIRTY);
    /* Recover only the separate synthetic ext4 journal, never mount the
       FAT device in this second boot. The host checks whole raw SHA. */
    for(unsigned i=0;i<30&&access("/dev/vdb",F_OK);++i)usleep(100000);NEED(!access("/dev/vdb",F_OK));
    NEED(!mount("/dev/vdb","/journal","ext4",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL));
    NEED(!umount2("/journal",0));
    puts("GUEST pre-mount dirty FAT refused; no FAT mount");shutdown_guest(1);
 }
 /* mode 2 is the historical reproduction of the missing production gate. */
 NEED(pre==AVFH_CLEAR||(mode==2&&pre==AVFH_DIRTY));
 if(mode){for(unsigned i=0;i<30&&access("/dev/vdb",F_OK);++i)usleep(100000);NEED(!access("/dev/vdb",F_OK));NEED(!mount("/dev/vdb","/journal","ext4",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL));}
 NEED(!mount("/dev/vda","/volume","vfat",MS_NOSUID|MS_NODEV|MS_NOEXEC,"shortname=winnt,utf8=1,errors=remount-ro"));
 uint32_t pmj,pmn;uint64_t psq;observed_identity(&pmj,&pmn,&psq);
 atlas_vfat_preflight *already=NULL;
 NEED(atlas_vfat_preflight_open("vda",pmj,pmn,psq,&already)==AVPF_BUSY&&!already);
 puts("GUEST mounted block device preflight refused");
 struct statfs fs;NEED(!statfs("/volume",&fs)&&(unsigned long)fs.f_type==MSDOS_SUPER_MAGIC);
 struct statx sx;NEED(!statx(AT_FDCWD,"/volume",AT_SYMLINK_NOFOLLOW,STATX_MNT_ID,&sx)&&(sx.stx_mask&STATX_MNT_ID));
 atlas_vfat_mount *m=NULL;int d=atlas_vfat_mount_open("/volume",sx.stx_mnt_id,sx.stx_dev_major,sx.stx_dev_minor,&m);
 printf("GUEST actual vfat admission code=%d\n",d);NEED(d==AVM_OK&&m);
 atlas_vfat_volume_receipt *receipt=NULL;d=atlas_vfat_volume_receipt_open(m,&receipt);printf("GUEST actual kernel receipt code=%d\n",d);NEED(d==AVDS_PRESENT&&receipt);
 atlas_vfat_exchange *v=NULL;NEED(atlas_vfat_exchange_open(m,&v).code==AVX_OK&&v);
 int external=atlas_vfat_mount_dup_fd(m);NEED(external>=0);
 static uint8_t old[515],new[4096],big[AVX_MAX_FILE];
 for(size_t i=0;i<sizeof old;++i)old[i]=(uint8_t)(i*17+3);
 for(size_t i=0;i<sizeof new;++i)new[i]=(uint8_t)(i*29+7);
 for(size_t i=0;i<sizeof big;++i)big[i]=(uint8_t)(i*5+11);
 uint8_t id[16];const char *j1="/journal/new",*j2="/journal/replace",*j3="/journal/big",*j4="/journal/exists";
 if(mode==2){
    int f1=open(j1,O_RDONLY|O_DIRECTORY|O_CLOEXEC),f2=open(j2,O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    NEED(f1>=0&&f2>=0);
    struct atlas_vfat_new_observation no;struct atlas_vfat_intent_observation ro;
    txn(id,1);d=atlas_vfat_intent_inspect_new_guarded(external,atlas_vfat_mount_guard,m,atlas_vfat_volume_receipt_observe,receipt,f1,jguard,(void*)j1,id,&no);
    printf("GUEST reboot create journal code=%d intent=%d\n",d,no.intent_code);NEED(d==AVX_VERIFY&&no.intent_code==AVI_INTENT_MISMATCH&&empty_bytes(&no.report,sizeof no.report));
    txn(id,21);d=atlas_vfat_intent_inspect_guarded(external,atlas_vfat_mount_guard,m,atlas_vfat_volume_receipt_observe,receipt,f2,jguard,(void*)j2,id,&ro);
    printf("GUEST reboot replace journal code=%d intent=%d\n",d,ro.intent_code);NEED(d==AVX_VERIFY&&ro.intent_code==AVI_INTENT_MISMATCH&&empty_bytes(&ro.report,sizeof ro.report));
    close(f1);close(f2);close(external);atlas_vfat_exchange_close(v);atlas_vfat_volume_receipt_close(receipt);atlas_vfat_mount_close(m);
    NEED(!umount2("/volume",0));NEED(!umount2("/journal",0));puts("GUEST cross-boot records preserved; no replay");shutdown_guest(1);
 }
 int fd1=journal(j1),fd2=journal(j2),fd3=journal(j3),fd4=journal(j4);
 if(mode){int parent=open("/journal",O_RDONLY|O_DIRECTORY|O_CLOEXEC);NEED(parent>=0);NEED(!fsync(parent));NEED(!close(parent));}
 struct atlas_vfat_intent_create_result c;struct atlas_vfat_new_observation no;
 txn(id,1);d=atlas_vfat_intent_create_new_guarded(v,"PC.TXT",old,sizeof old,fd1,jguard,(void*)j1,id,atlas_vfat_volume_receipt_observe,receipt,&c);
 printf("GUEST create code=%d phase=%d error=%d intent=%d\n",d,c.exchange.phase,c.exchange.error,c.intent_code);NEED(d==AVX_OK&&c.intent_persisted&&c.creation_started);
 NEED(atlas_vfat_intent_inspect_new_guarded(external,atlas_vfat_mount_guard,m,atlas_vfat_volume_receipt_observe,receipt,fd1,jguard,(void*)j1,id,&no)==AVX_OK&&no.report.state==AVXN_NEW_PRESENT);
 struct atlas_vfat_intent_replace_result r;struct atlas_vfat_intent_observation ro;
 txn(id,21);d=atlas_vfat_intent_replace_guarded(v,"PC.TXT",old,sizeof old,new,sizeof new,fd2,jguard,(void*)j2,id,atlas_vfat_volume_receipt_observe,receipt,&r);
 printf("GUEST replace code=%d phase=%d error=%d intent=%d\n",d,r.exchange.phase,r.exchange.error,r.intent_code);NEED(d==AVX_OK&&r.intent_persisted&&r.replacement_started);
 NEED(atlas_vfat_intent_inspect_guarded(external,atlas_vfat_mount_guard,m,atlas_vfat_volume_receipt_observe,receipt,fd2,jguard,(void*)j2,id,&ro)==AVX_OK&&ro.report.state==AVXR_NEW_ONLY);
 txn(id,41);d=atlas_vfat_intent_create_new_guarded(v,"BIG.BIN",big,sizeof big,fd3,jguard,(void*)j3,id,atlas_vfat_volume_receipt_observe,receipt,&c);
 printf("GUEST 4MiB create code=%d phase=%d error=%d intent=%d\n",d,c.exchange.phase,c.exchange.error,c.intent_code);NEED(d==AVX_OK&&c.intent_persisted);
 txn(id,61);d=atlas_vfat_intent_create_new_guarded(v,"PC.TXT",old,sizeof old,fd4,jguard,(void*)j4,id,atlas_vfat_volume_receipt_observe,receipt,&c);
 printf("GUEST existing target code=%d intent=%d\n",d,c.intent_code);NEED(d==AVX_EXISTS&&c.intent_persisted);
 static uint8_t check[AVX_MAX_FILE];size_t n=0;NEED(atlas_vfat_exchange_read(v,"PC.TXT",check,sizeof check,&n).code==AVX_OK&&n==sizeof new&&!memcmp(check,new,n));
 NEED(atlas_vfat_exchange_read(v,"BIG.BIN",check,sizeof check,&n).code==AVX_OK&&n==sizeof big&&!memcmp(check,big,n));
 NEED(atlas_vfat_exchange_read(v,"KEEP.TXT",check,sizeof check,&n).code==AVX_OK&&n==9&&!memcmp(check,"preserved",9));
 if(mode==3){
    /* Exact stop point after transaction fsync/readback, before eject or
       unmount; host terminates the child QEMU, not the physical computer. */
    puts("GUEST VIRTUAL CUT READY");for(;;)pause();
 }
 NEED(atlas_vfat_exchange_prepare_eject(v).code==AVX_OK);
 close(fd1);close(fd2);close(fd3);close(fd4);close(external);atlas_vfat_exchange_close(v);atlas_vfat_volume_receipt_close(receipt);atlas_vfat_mount_close(m);
 NEED(!umount2("/volume",0));puts("GUEST normal unmount completed");
 NEED(!mount("/dev/vda","/volume","vfat",MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC,"shortname=winnt,utf8=1,errors=remount-ro"));
 NEED(!statx(AT_FDCWD,"/volume",AT_SYMLINK_NOFOLLOW,STATX_MNT_ID,&sx)&&(sx.stx_mask&STATX_MNT_ID));
 m=NULL;d=atlas_vfat_mount_open("/volume",sx.stx_mnt_id,sx.stx_dev_major,sx.stx_dev_minor,&m);
 printf("GUEST read-only admission rejected code=%d\n",d);NEED(d==AVM_READONLY&&!m);
 NEED(!umount2("/volume",0));
 NEED(!mount("/dev/vda","/volume","vfat",MS_NOSUID|MS_NODEV,"shortname=winnt,utf8=1,errors=remount-ro"));
 NEED(!statx(AT_FDCWD,"/volume",AT_SYMLINK_NOFOLLOW,STATX_MNT_ID,&sx)&&(sx.stx_mask&STATX_MNT_ID));
 m=NULL;d=atlas_vfat_mount_open("/volume",sx.stx_mnt_id,sx.stx_dev_major,sx.stx_dev_minor,&m);
 printf("GUEST unsafe exec admission rejected code=%d\n",d);NEED(d==AVM_UNSAFE&&!m);
 NEED(!umount2("/volume",0));
 if(mode==1){int jf=open("/journal",O_RDONLY|O_DIRECTORY|O_CLOEXEC);NEED(jf>=0);NEED(!syncfs(jf));NEED(!close(jf));NEED(!umount2("/journal",0));puts("GUEST persistent journal cleanly unmounted");}
 shutdown_guest(1);
}
