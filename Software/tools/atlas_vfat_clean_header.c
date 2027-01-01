#include "atlas_vfat_clean_header.h"
#include <string.h>
#include <stdlib.h>

/* FAT32 on-disk fields are little-endian, not native packed structs.
 * Linux also uses the otherwise undocumented extended BPB state byte
 * at offset 65 to retain an unclean-mount flag. Check both mechanisms. */
static uint16_t le16(const uint8_t *p){
    return (uint16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));
}
static uint32_t le32(const uint8_t *p){
    return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static int sector_ok(uint32_t n){return n==512||n==1024||n==2048||n==4096;}
static int signature(const uint8_t *b){
    return b[510]==0x55&&b[511]==0xaa&&((b[0]==0xeb&&b[2]==0x90)||b[0]==0xe9);
}
static int read_sector(atlas_vfat_header_read_fn read,void *ctx,uint64_t lba,
    uint32_t sector,uint64_t capacity,uint8_t *out){
    if(capacity<sector||lba>(capacity-sector)/sector)return AVFH_UNSUPPORTED;
    memset(out,0,sector);
    return read(ctx,lba*sector,out,sector)==0?AVFH_CLEAR:AVFH_IO;
}
int atlas_vfat_clean_header(atlas_vfat_header_read_fn read,void *ctx,uint64_t capacity,
    uint32_t sector,struct atlas_vfat_header_report *out){
    if(!out)return AVFH_INVALID;
    memset(out,0,sizeof *out);
    if(!read||!sector_ok(sector)||capacity<sector||capacity%sector)return AVFH_INVALID;
    uint8_t primary[4096],backup[4096],fat[4096];
    int rc=read_sector(read,ctx,0,sector,capacity,primary);
    if(rc)return rc;
    if(!signature(primary))return AVFH_INCONSISTENT;
    uint32_t spc=primary[13],reserved=le16(primary+14),total=le32(primary+32),
        fatsz=le32(primary+36),root=le32(primary+44),info=le16(primary+48),
        backup_lba=le16(primary+50);
    /* Deliberately limited profile: a complete volume, version zero,
     * no single-active FAT mode, two copies and a distinct backup boot.
     * Do not interpret FAT16/exFAT or a partition table as FAT32. */
    if(le16(primary+11)!=sector||!spc||(spc&(spc-1))||
       (uint64_t)sector*spc>32768||!reserved||primary[16]!=2||
       le16(primary+17)||le16(primary+19)||le16(primary+22)||
       !(primary[21]==0xf0||primary[21]>=0xf8)||!total||
       (uint64_t)total*sector!=capacity||!fatsz||le16(primary+40)||
       le16(primary+42)||!info||info>=reserved||!backup_lba||
       backup_lba>=reserved||backup_lba==info||backup_lba+info>=reserved)
        return AVFH_UNSUPPORTED;
    uint64_t first_data=(uint64_t)reserved+2*(uint64_t)fatsz;
    if(first_data>=total)return AVFH_UNSUPPORTED;
    uint64_t clusters=((uint64_t)total-first_data)/spc;
    if(clusters<65525||clusters>0x0fffffee||
       (uint64_t)fatsz*sector/4<clusters+2||root<2||root>clusters+1)
        return AVFH_UNSUPPORTED;
    rc=read_sector(read,ctx,backup_lba,sector,capacity,backup);
    if(rc)return rc;
    /* Compare geometry and extended identity; do not compare executable
     * boot code or unrelated padding, and classify the state separately. */
    if(!signature(backup)||memcmp(primary+11,backup+11,54)||
       memcmp(primary+66,backup+66,24))
        return AVFH_INCONSISTENT;
    uint8_t boot0=primary[65],boot1=backup[65];
    if((boot0|boot1)&~1u)return AVFH_UNSUPPORTED;
    uint32_t e[2];
    for(unsigned i=0;i<2;++i){
        rc=read_sector(read,ctx,(uint64_t)reserved+(uint64_t)i*fatsz,sector,capacity,fat);
        if(rc)return rc;
        uint32_t e0=le32(fat)&0x0fffffff;
        e[i]=le32(fat+4)&0x0fffffff;
        if(e0!=(0x0fffff00u|primary[21])||
           (e[i]&0x03ffffffu)!=0x03ffffffu)return AVFH_INCONSISTENT;
    }
    if(!(e[0]&0x04000000u)||!(e[1]&0x04000000u))return AVFH_HARD_ERROR;
    if((boot0|boot1)||!(e[0]&0x08000000u)||!(e[1]&0x08000000u))return AVFH_DIRTY;
    out->sector_bytes=sector;out->volume_bytes=capacity;
    out->cluster_count=(uint32_t)clusters;
    out->boot_status[0]=boot0;out->boot_status[1]=boot1;
    out->fat1[0]=e[0];out->fat1[1]=e[1];
    return AVFH_CLEAR;
}
struct atlas_vfat_transition_witness {
    uint32_t sector;
    unsigned count;
    int failure,active,closed;
    uint64_t offsets[4];
    uint8_t bytes[4][4096];
};
struct capture_state {
    atlas_vfat_transition_witness *w;
    atlas_vfat_header_read_fn read;
    void *ctx;
};
static int capture(void *ctx,uint64_t offset,void *dst,size_t bytes){
    struct capture_state *c=ctx;
    atlas_vfat_transition_witness *w=c->w;
    if(w->count>=4||bytes!=w->sector||c->read(c->ctx,offset,dst,bytes))return -1;
    w->offsets[w->count]=offset;
    memcpy(w->bytes[w->count++],dst,bytes);
    return 0;
}
void atlas_vfat_transition_witness_close(atlas_vfat_transition_witness *w){free(w);}
int atlas_vfat_transition_witness_open(atlas_vfat_header_read_fn read,void *ctx,
    uint64_t capacity,uint32_t sector,atlas_vfat_transition_witness **out){
    if(!out)return AVFH_INVALID;
    *out=NULL;
    if(!read||!sector_ok(sector)||capacity<sector||capacity%sector)return AVFH_INVALID;
    atlas_vfat_transition_witness *w=calloc(1,sizeof *w);
    if(!w)return AVFH_IO;
    w->sector=sector;
    struct capture_state c={w,read,ctx};struct atlas_vfat_header_report r;
    int rc=atlas_vfat_clean_header(capture,&c,capacity,sector,&r);
    if(rc==AVFH_CLEAR&&(w->count!=4||w->offsets[0]!=0||w->bytes[0][65]!=0))rc=AVFH_INCONSISTENT;
    if(rc!=AVFH_CLEAR){free(w);return rc;}
    *out=w;return AVFH_CLEAR;
}
int atlas_vfat_transition_witness_check(atlas_vfat_transition_witness *w,
    atlas_vfat_header_read_fn read,void *ctx,int dirty){
    if(!w)return AVFH_INVALID;
    if(w->failure)return w->failure;
    if(w->active||!read||(dirty!=0&&dirty!=1))return w->failure=AVFH_INVALID;
    uint8_t observed[4096];
    for(unsigned i=0;i<4;i++){
        if(read(ctx,w->offsets[i],observed,w->sector))return w->failure=AVFH_IO;
        if(i==0){
            if(observed[65]!=(uint8_t)dirty)return w->failure=AVFH_INCONSISTENT;
            observed[65]=0;
        }
        if(memcmp(observed,w->bytes[i],w->sector))return w->failure=AVFH_INCONSISTENT;
    }
    return AVFH_TRANSITION_MATCH;
}
int atlas_vfat_transition_witness_begin_active(atlas_vfat_transition_witness *w,
    atlas_vfat_header_read_fn read,void *ctx){
    int rc=atlas_vfat_transition_witness_check(w,read,ctx,1);
    if(rc==AVFH_TRANSITION_MATCH)w->active=1;
    return rc;
}
int atlas_vfat_transition_witness_check_active(atlas_vfat_transition_witness *w,
    atlas_vfat_header_read_fn read,void *ctx,int dirty){
    if(!w)return AVFH_INVALID;
    if(w->failure)return w->failure;
    if(!w->active||!read||(dirty!=0&&dirty!=1)||(w->closed&&dirty))return w->failure=AVFH_INVALID;
    uint8_t observed[4096];
    for(unsigned i=0;i<4;i++){
        if(read(ctx,w->offsets[i],observed,w->sector))return w->failure=AVFH_IO;
        if(i==0){
            if(observed[65]!=(uint8_t)dirty)return w->failure=AVFH_INCONSISTENT;
            observed[65]=0;
        }
        /* Only reserved FAT[0], FAT[1] bytes are immutable while the
         * qualified service allocates/frees ordinary data clusters. */
        if(memcmp(observed,w->bytes[i],i<2?w->sector:8u))return w->failure=AVFH_INCONSISTENT;
    }
    if(!dirty)w->closed=1;
    return AVFH_ACTIVE_MATCH;
}
const char *atlas_vfat_header_description(int code){
    switch(code){
        case AVFH_ACTIVE_MATCH:return "Expected FAT32 active or closed header observed; not a full filesystem check";
        case AVFH_TRANSITION_MATCH:return "Exact expected FAT32 transition observed; no mount or write authority";
        case AVFH_CLEAR:return "Checked FAT32 header flags clear; not a mount authorization";
        case AVFH_DIRTY:return "Unclean shutdown recorded; keep unmounted for explicit offline inspection";
        case AVFH_HARD_ERROR:return "Previous read/write error recorded; keep unmounted for explicit inspection";
        case AVFH_INCONSISTENT:return "FAT32 boot or reserved FAT entries inconsistent; do not repair automatically";
        case AVFH_UNSUPPORTED:return "Unsupported or unqualified FAT32 volume geometry or flags";
        case AVFH_IO:return "FAT32 header read failed; no write authorization";
        case AVFH_INVALID:return "Invalid read-only header check parameters";
        default:return "Unknown FAT32 header check error";
    }
}
