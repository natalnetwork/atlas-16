/* Disposable regular directories and synthetic mountinfo only.
 * Runs both native Linux and emulated Cortex-A9 userspace. */
#define _GNU_SOURCE
#include "atlas_vfat_retained_status.h"
#include "atlas_vfat_intent.h"
#include "atlas_internal_ext4_mountinfo.h"
#include <assert.h>
#include <fcntl.h>
#include <limits.h>
#include <openssl/evp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
struct sample { char path[PATH_MAX];atlas_mount_witness *w;int fd; };
static struct sample admit_fixture(const char *root,const char *name){
    struct sample s={.w=NULL,.fd=-1};int n=snprintf(s.path,sizeof s.path,"%s/%s",root,name);
    assert(n>0&&(size_t)n<sizeof s.path&&!mkdir(s.path,0700));
    int rc=atlas_mount_witness_open(s.path,&s.w);if(rc!=AMW_OK)fprintf(stderr,"Mount witness admission refused: %d (%s)\n",rc,atlas_mount_witness_description(rc));assert(rc==AMW_OK);
    s.fd=open(s.path,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(s.fd>=0);return s;
}
static void close_fixture(struct sample *s){atlas_mount_witness_close(s->w);assert(!close(s->fd));}
static unsigned observations;
static void check(atlas_mount_witness *w,int fd,int code,uint32_t profile){
    struct atlas_vfat_retained_status s;memset(&s,0xff,sizeof s);
    assert(atlas_vfat_retained_status_observe(w,fd,&s)==code);
    assert(s.version==1&&s.code==(uint32_t)code&&s.profile==profile&&
           s.flags==(AVRS_OUTCOME_UNKNOWN|AVRS_DO_NOT_RETRY|(code==AVI_INTENT_OK?AVRS_RETAINED_PRESENT:0)));
    observations++;
    printf("%u:%u:%u:%u\n",s.version,s.code,s.profile,s.flags);
}
static void mk_digest(const char *s,struct atlas_vfat_content_identity *i){
    unsigned n=0;i->size=(uint32_t)strlen(s);
    assert(EVP_Digest(s,i->size,i->digest,&n,EVP_sha256(),NULL)==1&&n==32);
}
static void scope_check(const char *s,int expected){
    assert(atlas_internal_ext4_mountinfo_check(s,strlen(s),42,179,3)==expected);
    printf("scope:%d\n",expected);
}
int main(int argc,char **argv){
    assert(argc==2&&argv[1][0]=='/');
    _Static_assert(sizeof(struct atlas_vfat_retained_status)==16,"unexpected ABI");
    struct sample a=admit_fixture(argv[1],"replace");
    struct atlas_vfat_intent i={0};for(unsigned k=0;k<16;k++)i.transaction[k]=(uint8_t)(k+1);
    for(unsigned k=0;k<32;k++)i.volume_receipt[k]=(uint8_t)(k+1);
    memcpy(i.name,"PC.TXT",7);mk_digest("old",&i.old);mk_digest("new",&i.new_content);
    check(a.w,a.fd,AVI_INTENT_NOT_FOUND,0);
    assert(atlas_vfat_intent_create_guarded(a.fd,atlas_mount_witness_guard,a.w,&i)==AVI_INTENT_OK);
    uint8_t before[184],after[184];int f=openat(a.fd,"INTENT.AVI",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);assert(f>=0&&read(f,before,sizeof before)==sizeof before&&!close(f));
    check(a.w,a.fd,AVI_INTENT_OK,AVI_PROFILE_REPLACE);
    f=openat(a.fd,"INTENT.AVI",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);assert(f>=0&&read(f,after,sizeof after)==sizeof after&&!close(f)&&!memcmp(before,after,sizeof before));
    int lock=open(a.path,O_RDONLY|O_DIRECTORY);assert(lock>=0&&!flock(lock,LOCK_EX|LOCK_NB));
    check(a.w,a.fd,AVI_INTENT_BUSY,0);assert(!close(lock));
    check(NULL,a.fd,AVI_INTENT_INVALID,0);check(a.w,-1,AVI_INTENT_INVALID,0);
    struct sample b=admit_fixture(argv[1],"other");check(a.w,b.fd,AVI_INTENT_LOST,0);check(a.w,a.fd,AVI_INTENT_LOST,0);
    close_fixture(&a);close_fixture(&b);
    struct sample c=admit_fixture(argv[1],"create");struct atlas_vfat_new_intent n={0};
    memcpy(n.transaction,i.transaction,16);memcpy(n.volume_receipt,i.volume_receipt,32);memcpy(n.name,i.name,13);n.new_content=i.new_content;
    assert(atlas_vfat_new_intent_create_guarded(c.fd,atlas_mount_witness_guard,c.w,&n)==AVI_INTENT_OK);
    check(c.w,c.fd,AVI_INTENT_OK,AVI_PROFILE_CREATE);
    f=openat(c.fd,"INTENT.AVI",O_RDWR|O_CLOEXEC|O_NOFOLLOW);assert(f>=0&&pread(f,before,sizeof before,0)==sizeof before);
    uint8_t x=(uint8_t)(before[183]^1);assert(pwrite(f,&x,1,183)==1);
    check(c.w,c.fd,AVI_INTENT_CORRUPT,0);assert(pwrite(f,before+183,1,183)==1&&!close(f));
    check(c.w,c.fd,AVI_INTENT_OK,AVI_PROFILE_CREATE);
    char moved[PATH_MAX];int q=snprintf(moved,sizeof moved,"%s/moved",argv[1]);assert(q>0&&(size_t)q<sizeof moved);
    assert(!rename(c.path,moved)&&!mkdir(c.path,0700));check(c.w,c.fd,AVI_INTENT_LOST,0);
    assert(!rmdir(c.path)&&!rename(moved,c.path));check(c.w,c.fd,AVI_INTENT_LOST,0);close_fixture(&c);
    assert(observations==12);
    #define ROOT "19 12 0:34 / / rw - overlay overlay rw\n43 19 0:35 / /run rw,nosuid,nodev - tmpfs tmpfs rw\n"
    #define EXT "42 43 179:3 / /run/atlas16/internal rw,nosuid,nodev,noexec,relatime - ext4 /dev/mmcblk0p3 rw\n"
    scope_check(ROOT EXT,AVR_PRESENT);
    scope_check(ROOT,AVR_ABSENT_SCOPE_ONLY);
    scope_check(ROOT EXT "44 19 179:3 / /mnt/alias rw - ext4 /dev/mmcblk0p3 rw\n",AVR_DEVICE_ALIAS);
    scope_check(ROOT EXT "44 42 0:40 / /run/atlas16/internal/atlas16/journal rw - tmpfs tmpfs rw\n",AVR_PATH_CONFLICT);
    scope_check(ROOT "42 43 179:3 / /run/atlas16/internal rw,nosuid,nodev,noexec master:1 - ext4 /dev/mmcblk0p3 rw\n",AVR_PROPAGATING);
    scope_check(ROOT "42 43 179:3 / /run/atlas16/internal rw,nosuid,nodev,noexec - vfat /dev/mmcblk0p3 rw\n",AVR_IDENTITY_CHANGED);
    puts("PASS 12 actual retained observations and six pure internal mount scopes");
    return 0;
}
