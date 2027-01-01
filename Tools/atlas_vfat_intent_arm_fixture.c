/* Portable host-only actual durable intent composition test. Ordinary
 * disposable files and a synthetic FD-bound identity, never a vfat mount
 * or production volume authorization. */
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "atlas_vfat_intent_replace.h"

struct fixture {const char *root; int mode; unsigned samples;};
static int guarded(void *opaque,int fd){
    struct fixture *f=opaque;struct stat a,b;
    if(stat(f->root,&a)||fstat(fd,&b)||a.st_dev!=b.st_dev||a.st_ino!=b.st_ino)return ESTALE;
    return 0;
}
static int present(int fd,const char *name){struct stat s;return !fstatat(fd,name,&s,AT_SYMLINK_NOFOLLOW);}
static int receipt(void *opaque,int fd,uint8_t out[32]){
    struct fixture *f=opaque;int rc=guarded(f,fd);if(rc)return rc;
    for(unsigned i=0;i<32;i++)out[i]=(uint8_t)(i+1);
    ++f->samples;
    if((f->mode==1&&f->samples>1)||(f->mode==2&&present(fd,"ATLASNEW.TMP"))||(f->mode==3&&present(fd,"PC.TXT")))memset(out,0xa5,32);
    return 0;
}
#ifdef ATLAS_FAULT_FIXTURE
void set_fault(int,int,int,int,int);
static void fault_before(const char *kind){
    const struct {const char *name;int k,n,e;} cases[]={
        {"fault-intent-write",3,1,EIO},{"fault-intent-file-sync",1,1,EIO},{"fault-intent-dir-sync",1,2,EIO},
        {"fault-stage-write",3,2,ENOSPC},{"fault-stage-sync",1,3,EIO},{"fault-stage-read",4,1,EIO},
        {"fault-rename-unsupported",5,1,EOPNOTSUPP},{"fault-rename-uncertain",5,1,EIO},
        {"fault-final-sync",1,4,EIO},{"fault-final-syncfs",2,1,EIO},{"fault-final-read",4,2,EIO}};
    for(size_t i=0;i<sizeof cases/sizeof cases[0];++i)if(!strcmp(kind,cases[i].name)){set_fault(cases[i].k,cases[i].n,cases[i].e,1,0);return;}
    assert(!"unknown fault fixture");
}
#endif
static int zeroed(const void *p,size_t n){const uint8_t *q=p;for(size_t i=0;i<n;++i)if(q[i])return 0;return 1;}
int main(int argc,char **argv){
    assert(argc==4); const char *kind=argv[1]; struct fixture ext={argv[2],0,0},journal={argv[3],0,0};
    int efd=open(ext.root,O_RDONLY|O_DIRECTORY|O_CLOEXEC),jfd=open(journal.root,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(efd>=0&&jfd>=0);
    size_t n=!strcmp(kind,"empty")?0:!strcmp(kind,"max")?AVX_MAX_FILE:515;
    uint8_t *data=malloc(n?n:1);assert(data);data[0]=0;for(size_t i=0;i<n;++i)data[i]=(uint8_t)(i*17u+3u);
    static const char old[]="old";uint8_t txn[16],wrong[16];for(unsigned i=0;i<16;++i){txn[i]=(uint8_t)(i+1);wrong[i]=(uint8_t)(i+2);}
    atlas_vfat_exchange *v=NULL;assert(atlas_vfat_exchange_open_guarded(efd,guarded,&ext,&v).code==AVX_OK&&v);
    int code,intent,persisted,started,obs,wrong_code,wrong_zero,repeat=0;
    unsigned state,match,stage,backup;
    if(!strcmp(kind,"replace")){
        struct atlas_vfat_intent_replace_result r;
        code=atlas_vfat_intent_replace_guarded(v,"PC.TXT",old,3,data,n,jfd,guarded,&journal,txn,receipt,&ext,&r);
        assert(code==r.exchange.code);intent=r.intent_code;persisted=r.intent_persisted;started=r.replacement_started;
        struct atlas_vfat_intent_observation z;
        obs=atlas_vfat_intent_inspect_guarded(efd,guarded,&ext,receipt,&ext,jfd,guarded,&journal,txn,&z);
        assert(obs==z.exchange.code);state=z.report.state;match=z.report.target.match;stage=z.report.stage.present;backup=z.report.backup.present;
        wrong_code=atlas_vfat_intent_inspect_guarded(efd,guarded,&ext,receipt,&ext,jfd,guarded,&journal,wrong,&z);wrong_zero=zeroed(&z.report,sizeof z.report);
        struct atlas_vfat_new_intent other;uint8_t vol[32];assert(!receipt(&ext,efd,vol));assert(atlas_vfat_new_intent_read_guarded(jfd,guarded,&journal,txn,vol,&other)==AVI_INTENT_CORRUPT&&zeroed(&other,sizeof other));
    }else{
        if(!strcmp(kind,"receipt-drift"))ext.mode=1;
        if(!strcmp(kind,"stage-loss"))ext.mode=2;
        if(!strcmp(kind,"publication-loss"))ext.mode=3;
        struct atlas_vfat_intent_create_result r;
#ifdef ATLAS_FAULT_FIXTURE
        fault_before(kind);
#endif
        code=atlas_vfat_intent_create_new_guarded(v,"PC.TXT",data,n,jfd,guarded,&journal,txn,receipt,&ext,&r);
        assert(code==r.exchange.code);intent=r.intent_code;persisted=r.intent_persisted;started=r.creation_started;
        ext.mode=0;
#ifdef ATLAS_FAULT_FIXTURE
        set_fault(0,0,0,0,0);
#endif
        struct atlas_vfat_new_observation z;
        obs=atlas_vfat_intent_inspect_new_guarded(efd,guarded,&ext,receipt,&ext,jfd,guarded,&journal,txn,&z);
        assert(obs==z.exchange.code);state=z.report.state;match=z.report.target.match;stage=z.report.stage.present;backup=z.report.backup.present;
        wrong_code=atlas_vfat_intent_inspect_new_guarded(efd,guarded,&ext,receipt,&ext,jfd,guarded,&journal,wrong,&z);wrong_zero=zeroed(&z.report,sizeof z.report);
        struct atlas_vfat_intent other;uint8_t vol[32];assert(!receipt(&ext,efd,vol));assert(atlas_vfat_intent_read_guarded(jfd,guarded,&journal,txn,vol,&other)==AVI_INTENT_CORRUPT&&zeroed(&other,sizeof other));
        data[0]^=1;repeat=atlas_vfat_intent_create_new_guarded(v,"PC.TXT",data,n,jfd,guarded,&journal,txn,receipt,&ext,&r);assert(repeat!=AVX_OK&&!r.creation_started);
    }
    /* Reopen journal-only evidence without an external volume observer or
     * receipt. Even a durable intent is not proof of commit. */
    struct atlas_vfat_intent_summary summary;
    int summary_code=atlas_vfat_intent_summary_guarded(jfd,guarded,&journal,&summary);
    if(!strcmp(kind,"fault-intent-write")){
        assert(summary_code==AVI_INTENT_CORRUPT&&zeroed(&summary,sizeof summary));
    }else{
        assert(summary_code==AVI_INTENT_OK&&summary.new_size==n&&!strcmp(summary.name,"PC.TXT"));
        assert(summary.profile==(!strcmp(kind,"replace")?AVI_PROFILE_REPLACE:AVI_PROFILE_CREATE));
        assert(summary.old_size==(!strcmp(kind,"replace")?3u:0u));
    }
    printf("summary=%d summary_profile=%u ",summary_code,summary.profile);
    printf("code=%d intent=%d persisted=%d started=%d obs=%d state=%u match=%u stage=%u backup=%u wrong=%d zero=%d repeat=%d\n",code,intent,persisted,started,obs,state,match,stage,backup,wrong_code,wrong_zero,repeat);
    atlas_vfat_exchange_close(v);assert(!close(efd)&&!close(jfd));free(data);return 0;
}
