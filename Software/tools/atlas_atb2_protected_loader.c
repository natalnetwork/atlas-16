#include "atlas_atb2_protected_loader.h"
#include <openssl/evp.h>
#include <stdlib.h>
#include <string.h>
struct binding {atlas_kio_client *kio;atlas_file_admin *admin;};
static int rd(void *ctx,unsigned word,uint32_t *value)
{
 struct binding *b=ctx;
 if(word>15&&(word<30||word>32))return -1;
 return atlas_kio_client_read32(b->kio,ATLAS_KIO_ATB2,word,value);
}
static int wr(void *ctx,unsigned word,uint32_t value)
{
 struct binding *b=ctx;
 if((word<16||word>28)&&(word<33||word>36))return -1;
 return atlas_kio_client_write32(b->kio,ATLAS_KIO_ATB2,word,value);
}
static int pulse(void *ctx){struct binding *b=ctx;return atlas_file_admin_heartbeat(b->admin);}
static void revoke(void *ctx){struct binding *b=ctx;atlas_kio_client_revoke(b->kio);}
enum atlas_atb2_result atlas_atb2_load_protected(atlas_kio_client *kio,const uint8_t *image,size_t size,
 const uint8_t expected[32],bool run,atlas_atb2_receipt *receipt,atlas_file_admin **out)
{
 if(out)*out=NULL;
 if(receipt)memset(receipt,0,sizeof *receipt);
 if(!out||!receipt||!kio||!image||!expected||size!=2u*ATLAS_ATB2_WORDS)return ATB2_BAD_INPUT;
 uint8_t pin[32],digest[32];unsigned len=0;memcpy(pin,expected,32);
 uint8_t *copy=malloc(size);if(!copy)return ATB2_BAD_INPUT;
 memcpy(copy,image,size);
 // Independently verify immutable input before issuing even the AFSM claim.
 if(EVP_Digest(copy,size,digest,&len,EVP_sha256(),NULL)!=1||len!=32||memcmp(digest,pin,32)){free(copy);return ATB2_BAD_INPUT;}
 struct binding b={kio,NULL};atlas_file_admin_io aio;
 if(atlas_kio_client_admin_io(kio,&aio)||atlas_file_admin_open_document_hid(&aio,256,&b.admin)||
  atlas_file_admin_claim_loader(b.admin))goto lost;
 atlas_atb2_io io={&b,rd,wr,pulse,revoke};
 if(atlas_atb2_load(&io,copy,size,pin,run,receipt)!=ATB2_OK)goto lost;
 *out=b.admin;free(copy);return ATB2_OK;
 lost:atlas_kio_client_revoke(kio);atlas_file_admin_destroy(b.admin);
 memset(receipt,0,sizeof *receipt);free(copy);return ATB2_REVOKE_REQUESTED;
}
