#include "atlas_sd_boot_receipt.h"
static void erase(void *out,size_t n){uint8_t *p=out;while(n--)*p++=0;}
static void copy(uint8_t *d,const uint8_t *s,size_t n){while(n--)*d++=*s++;}
static int equal(const uint8_t *a,const uint8_t *b,size_t n){while(n--)if(*a++!=*b++)return 0;return 1;}
static int nonzero(const uint8_t *p,size_t n){unsigned v=0;if(!p)return 0;while(n--)v|=*p++;return v!=0;}
static void put32(uint8_t *p,uint32_t x){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(x>>(24-8*i));}
static uint32_t get32(const uint8_t *p){uint32_t x=0;for(unsigned i=0;i<4;i++)x=(x<<8)|p[i];return x;}
static void put64(uint8_t *p,uint64_t x){put32(p,(uint32_t)(x>>32));put32(p+4,(uint32_t)x);}
static uint64_t get64(const uint8_t *p){return ((uint64_t)get32(p)<<32)|get32(p+4);}
static int valid_sectors(uint64_t n){return n&&n<UINT64_C(0x100000000);}
static int valid_cid(const uint8_t *p){
    unsigned v=0,w=0;for(unsigned i=0;i<16;i++){v|=p[i];w|=p[i]^255u;}return v&&w;
}
static void cid_bytes(const struct asbr_observation *o,uint8_t *out){for(unsigned i=0;i<4;i++)put32(out+i*4,o->cid[i]);}
static int valid_obs(const struct asbr_observation *o){
    if(!o||o->controller!=0||o->partition!=1||o->sector_bytes!=512||o->is_sd!=1||!valid_sectors(o->sectors))return 0;
    uint8_t cid[16];cid_bytes(o,cid);return valid_cid(cid);
}
static int same_obs(const struct asbr_observation *a,const struct asbr_observation *b){
    if(a->controller!=b->controller||a->partition!=b->partition||a->sector_bytes!=b->sector_bytes||a->is_sd!=b->is_sd||a->sectors!=b->sectors)return 0;
    for(unsigned i=0;i<4;i++)if(a->cid[i]!=b->cid[i])return 0;
    return 1;
}
int asbr_observe(struct asbr_state *s,unsigned stage,const struct asbr_observation *o){
    if(!s||s->used||s->failed)return 0;
    if(stage!=s->next||stage>=4||!valid_obs(o)||(stage&&!same_obs(&s->pinned,o))){s->failed=1;return 0;}
    if(!stage)s->pinned=*o;
    s->next++;return 1;
}
int asbr_make(struct asbr_state *s,uint8_t *out,size_t n,const uint8_t nonce[16],const uint8_t kernel[32],const uint8_t dtb[32],unsigned flags){
    if(out)erase(out,n<ASBR_WIRE_BYTES?n:ASBR_WIRE_BYTES);
    if(!s||s->used||s->failed)return 0;
    s->used=1;
    if(!out||n!=ASBR_WIRE_BYTES||s->next!=4||!valid_obs(&s->pinned)||flags!=ASBR_REQUIRED||
       !nonzero(nonce,16)||!nonzero(kernel,32)||!nonzero(dtb,32))return 0;
    out[0]='A';out[1]='T';out[2]='S';out[3]='D';out[4]=1;out[7]=ASBR_WIRE_BYTES;
    put32(out+8,flags);copy(out+16,nonce,16);cid_bytes(&s->pinned,out+32);
    put64(out+48,s->pinned.sectors);put32(out+56,512);out[63]=1;
    copy(out+64,kernel,32);copy(out+96,dtb,32);
    return 1;
}
int asbr_validate(const uint8_t *r,size_t n,const uint8_t nonce[16],const uint8_t kernel[32],const uint8_t dtb[32],struct asbr_card *out){
    if(!out)return 0;
    erase(out,sizeof *out);
    if(!r||n!=ASBR_WIRE_BYTES||!nonzero(nonce,16)||!nonzero(kernel,32)||!nonzero(dtb,32)||
       r[0]!='A'||r[1]!='T'||r[2]!='S'||r[3]!='D'||r[4]!=1||r[5]||r[6]||r[7]!=ASBR_WIRE_BYTES||
       get32(r+8)!=ASBR_REQUIRED||get32(r+12)||!equal(r+16,nonce,16)||!valid_cid(r+32)||
       !valid_sectors(get64(r+48))||get32(r+56)!=512||r[60]||r[61]||r[62]||r[63]!=1||
       !equal(r+64,kernel,32)||!equal(r+96,dtb,32))return 0;
    copy(out->cid,r+32,16);out->sectors=get64(r+48);return 1;
}
