#define _GNU_SOURCE
#include "atlas_sd_layout_live.h"
#include <fcntl.h>
#include <linux/fs.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#include <string.h>
/* No block device is opened here. If the running kernel lacks the
 * device-sequence ioctl, the caller receives a refusal, not a fallback. */
#ifndef BLKGETDISKSEQ
#define BLKGETDISKSEQ _IOR(0x12,128,uint64_t)
#endif
static int snapshot(int fd,struct atlas_sd_device disk,uint64_t seq,
                    unsigned char m[512],struct atlas_sd_layout_evidence *e){
    struct stat s;
    uint64_t bytes=0,actual_seq=0;
    int logical=0;
    if(fstat(fd,&s)||!S_ISBLK(s.st_mode)||major(s.st_rdev)!=disk.major||
       minor(s.st_rdev)!=disk.minor||ioctl(fd,BLKGETDISKSEQ,&actual_seq)||
       actual_seq!=seq||ioctl(fd,BLKSSZGET,&logical)||logical!=512||
       ioctl(fd,BLKGETSIZE64,&bytes)||!bytes||bytes%512||
       pread(fd,m,512,0)!=512||
       !atlas_sd_layout_inventory(disk,seq,bytes/512,e))return 0;
    return !ioctl(fd,BLKGETDISKSEQ,&actual_seq)&&actual_seq==seq;
}
static int same_device(struct atlas_sd_device a,struct atlas_sd_device b){
    return a.major==b.major&&a.minor==b.minor;
}
static int same_evidence(const struct atlas_sd_layout_evidence *a,
                         const struct atlas_sd_layout_evidence *b){
    if(a->total_sectors!=b->total_sectors||a->diskseq!=b->diskseq||
       a->sector_bytes!=b->sector_bytes||a->part_count!=b->part_count||
       !same_device(a->disk,b->disk))return 0;
    for(unsigned i=0;i<4;i++){
        const struct atlas_sd_layout_part *x=&a->parts[i],*y=&b->parts[i];
        if(x->index!=y->index||x->start!=y->start||x->size!=y->size||
           !same_device(x->device,y->device)||!same_device(x->parent,y->parent))return 0;
    }
    return 1;
}
int atlas_sd_layout_capture(int fd,struct atlas_sd_device disk,uint64_t seq,
                            struct atlas_sd_layout_result *r){
    if(!r)return 0;
    memset(r,0,sizeof *r);
    if(fd<0||!disk.major||!seq)return 0;
    int held=fcntl(fd,F_DUPFD_CLOEXEC,3);
    if(held<0)return 0;
    int flags=fcntl(held,F_GETFL);
    unsigned char a[512],b[512];
    struct atlas_sd_layout_evidence x,y;
    struct atlas_sd_layout_result out;
    int ok=flags>=0&&(flags&O_ACCMODE)==O_RDONLY&&
           snapshot(held,disk,seq,a,&x)&&snapshot(held,disk,seq,b,&y)&&
           !memcmp(a,b,sizeof a)&&same_evidence(&x,&y)&&
           atlas_sd_layout_check(a,sizeof a,&x,&out);
    close(held);
    if(ok)*r=out;
    return ok;
}
