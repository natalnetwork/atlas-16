#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include "atlas_native_office_selection.h"
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int observe(void *context,uint32_t expected,atlas_office_intent_notice *out)
{
    atlas_office_intent_notice *n=context;
    if(expected&&expected!=n->serial)return ATLAS_INTENT_NONE;
    *out=*n;return ATLAS_INTENT_OBSERVED;
}
/* Portable fixture guard, not the Linux mount-id witness (QEMU user
 * emulation cannot supply that actual mount identity). The same pinned
 * directory FD/device/inode and named directory are independently checked
 * for both CPU architectures; no real physical media is used. */
typedef struct { const char *path;struct stat pinned; } fixture;
static int guard(void *x,int fd){
    fixture *f=x;struct stat a,b;
    if(fstat(fd,&a)||stat(f->path,&b))return errno?errno:EIO;
    return a.st_dev==f->pinned.st_dev&&a.st_ino==f->pinned.st_ino&&
        b.st_dev==a.st_dev&&b.st_ino==a.st_ino&&S_ISDIR(a.st_mode)?0:EACCES;
}
static uint64_t le(const uint8_t *b,unsigned n){uint64_t v=0;for(unsigned i=0;i<n;i++)v|=(uint64_t)b[i]<<(8*i);return v;}
int main(int argc,char **argv)
{
    assert(argc==3);unsigned p=(unsigned)atoi(argv[2]);assert(p>=1&&p<=3);
    uint8_t in[102];assert(fread(in,1,sizeof in,stdin)==sizeof in);
    atlas_fwr_receipt r={0};r.generation=le(in,8);r.sectors=(uint32_t)le(in+8,4);memcpy(r.image_name,in+12,58);memcpy(r.digest,in+70,32);
    int fd=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);assert(fd>=0);fixture f={.path=argv[1]};assert(fstat(fd,&f.pinned)==0);atlas_store *store=NULL;
    assert(atlas_store_open_guarded(fd,3,NULL,0,NULL,0,NULL,NULL,guard,&f,&store)==FWR_OK);close(fd);
    atlas_office_intent_notice n={.boot=UINT64_C(0x1122334455667788),.generation=UINT64_C(0xdeadbeef01234567),.serial=0x12340001,.owner=77,.key_sequence=65535,.profile=(uint8_t)p,.mode=2,.bank=1,.save=1};
    atlas_office_selection_source src={&n,observe};atlas_office_selection *s=atlas_office_selection_create(store,&src,n.boot,n.generation);assert(s);
    atlas_office_selection_view v;assert(atlas_office_selection_begin(s,&r,&v)==FWR_OK);
    uint8_t bytes[ATLAS_OFFICE_DIALOG_BYTES];unsigned count=v.count?v.count:1;
    for(unsigned first=0;first<count;first+=ATLAS_OFFICE_DIALOG_ROWS){
        assert(atlas_office_selection_page(s,n.serial,(uint16_t)first,bytes,sizeof bytes)==FWR_OK);
        assert(fwrite(bytes,1,sizeof bytes,stdout)==sizeof bytes);
    }
    assert(atlas_office_selection_cancel(s,n.serial)==FWR_OK);
    assert(atlas_office_selection_page(s,n.serial,0,bytes,sizeof bytes)==FWR_STALE_GRANT);
    atlas_office_selection_destroy(s);atlas_store_close(store);return 0;
}
