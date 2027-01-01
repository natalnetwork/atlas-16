/* Actual C typed protected device/admin adapters with synthetic ioctl target.
 * The same full register model is exercised, no hardware or kernel access. */
#define main register_fixture_main
#include "test_atlas_atb2_loader.c"
#undef main
#include "../Software/tools/atlas_atb2_protected_loader.h"
struct fixture {
 struct bus b;
 struct atlas_kio_receipt receipt;
 unsigned afsm_seq,afsm_claims,afsm_heartbeats,revoked,afsm_version;
};
static int invoke(void *ctx,unsigned long op,void *arg,size_t size)
{
 struct fixture *f=ctx;
 if(op==ATLAS_KIO_REVOKE){assert(size==sizeof(struct atlas_kio_control));f->revoked++;f->b.active=false;return 0;}
 if(f->revoked)return -1;
 if(op==ATLAS_KIO_RECEIPT){
  struct atlas_kio_receipt_request *r=arg;assert(size==sizeof *r&&r->abi==ATLAS_KIO_ABI);
  r->receipt=f->receipt;return 0;
 }
 struct atlas_kio_word *w=arg;assert(size==sizeof *w&&w->abi==ATLAS_KIO_ABI);
 if(w->port==ATLAS_KIO_ATB2){assert(f->afsm_claims==1);return op==ATLAS_KIO_READ?read32(&f->b,w->word,&w->value):write32(&f->b,w->word,w->value);}
 assert(w->port==ATLAS_KIO_AFSM);
 if(op==ATLAS_KIO_READ){
  switch(w->word){
   case 0:w->value=0x4d534641;break;
   case 1:w->value=f->afsm_version;break;
   case 2:w->value=0x2032bu|(f->afsm_claims?0x4004u:0);
     if(f->b.phase>=4)w->value|=16;
     if(f->b.phase==5)w->value&=~32u;
     break;
   case 3:w->value=f->afsm_seq;break;
   case 10:w->value=f->afsm_seq>1;break;
   case 11:w->value=f->afsm_seq-1;break;
   case 17:w->value=f->b.phase;break;
   case 18:w->value=7;break;
   case 19:w->value=15;break;
   default:assert(0);
  }
  return 0;
 }
 assert(op==ATLAS_KIO_WRITE&&w->word==9&&w->value>>8==f->afsm_seq);
 unsigned cmd=w->value&255u;
 if(cmd==1){assert(f->afsm_claims==0);f->afsm_claims++;f->b.active=true;}
 else if(cmd==2){assert(f->afsm_claims==1);f->afsm_heartbeats++;}
 else assert(0);
 f->afsm_seq++;return 0;
}
#ifndef ATLAS_ATB2_PROTECTED_FIXTURE_ONLY
static atlas_kio_client *setup(struct fixture *f,unsigned version,enum fault fault)
{
 memset(f,0,sizeof *f);f->afsm_seq=1;f->afsm_version=version;f->b.fault=fault;
 struct atlas_kio_expected p;memset(p.kernel_boot,1,16);memset(p.bitstream,2,32);memset(p.qsys_map,3,32);
 f->receipt.event=4;memcpy(f->receipt.kernel_boot,p.kernel_boot,16);memcpy(f->receipt.bitstream,p.bitstream,32);
 memcpy(f->receipt.qsys_map,p.qsys_map,32);memset(f->receipt.exclusive_session,5,16);
 atlas_kio_client *c=NULL;assert(!atlas_kio_client_create(invoke,f,&p,&c)&&c);return c;
}
int main(void)
{
 struct fixture *f=malloc(sizeof *f);uint8_t *image=calloc(ATLAS_ATB2_WORDS,2),pin[32];unsigned len;
 assert(f&&image&&EVP_Digest(image,2u*ATLAS_ATB2_WORDS,pin,&len,EVP_sha256(),NULL)==1&&len==32);
 atlas_atb2_receipt r;atlas_file_admin *a=NULL;atlas_kio_client *c=setup(f,5,GOOD);
 pin[0]^=1;assert(atlas_atb2_load_protected(c,image,2u*ATLAS_ATB2_WORDS,pin,true,&r,&a)==ATB2_BAD_INPUT&&!a&&!f->afsm_claims&&!f->revoked);
 pin[0]^=1;
 assert(atlas_atb2_load_protected(c,image,2u*ATLAS_ATB2_WORDS,pin,true,&r,&a)==ATB2_OK&&a&&r.running&&f->b.go==180228&&f->afsm_claims==1&&f->afsm_heartbeats>1000);
 // Returned handle keeps the SAME lease and sequence alive.
 unsigned n=f->afsm_heartbeats;assert(!atlas_file_admin_heartbeat(a)&&f->afsm_heartbeats==n+1);
 atlas_file_admin_destroy(a);atlas_kio_client_destroy(c);assert(f->revoked==1);
 for(unsigned i=0;i<3;i++){
  c=setup(f,i==0?4:5,i==1?LOST_GO:GOOD);
  if(i==2)f->b.fault=FINAL_WRONG;
  assert(atlas_atb2_load_protected(c,image,2u*ATLAS_ATB2_WORDS,pin,true,&r,&a)==ATB2_REVOKE_REQUESTED&&!a&&!r.running&&f->revoked==1);
  assert(f->afsm_claims==(i!=0)&&!f->b.run_seen);
  atlas_kio_client_destroy(c);assert(f->revoked==1);
 }
 free(image);free(f);puts("PASS AFSM5 actual C admin/KIO adapter; full 180228 commands, heartbeat retained, 3 terminal faults, synthetic ioctl only");return 0;
}

#endif
