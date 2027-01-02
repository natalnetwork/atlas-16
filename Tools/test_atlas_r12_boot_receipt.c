#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "atlas_r12_boot_receipt.h"
static const char token[ATLAS_R12_TOKEN_LEN+1]="278A4E6C98B1DF30";
static void ready(struct atlas_r12_token_state *s)
{
    unsigned i;
    assert(atlas_r12_token_begin(s,token));
    for(i=0;i<ATLAS_R12_TOKEN_LEN;i++)assert(atlas_r12_token_byte(s,token,(unsigned char)token[i])==ATLAS_R12_WAIT);
    assert(atlas_r12_token_byte(s,token,'\r')==ATLAS_R12_ACCEPT);
}
int main(void)
{
    unsigned tests=0,i,j;
    struct atlas_r12_token_state s={0};
    unsigned char receipt[ATLAS_R12_RECEIPT_LEN],bad[ATLAS_R12_RECEIPT_LEN];
    ready(&s);tests++;
    assert(atlas_r12_boot_receipt_make(receipt,&s,token,ATLAS_R12_BOOT_REQUIRED,2,7));tests++;
    assert(atlas_r12_boot_receipt_validate(receipt,token));tests++;
    assert(!atlas_r12_boot_receipt_make(receipt,&s,token,ATLAS_R12_BOOT_REQUIRED,2,7));tests++;
    for(i=0;i<ATLAS_R12_RECEIPT_LEN;i++)for(j=0;j<8;j++){
        memcpy(bad,receipt,sizeof bad);bad[i]^=1u<<j;
        assert(!atlas_r12_boot_receipt_validate(bad,token));tests++;
    }
    for(i=0;i<ATLAS_R12_TOKEN_LEN;i++){
        memset(&s,0,sizeof s);assert(atlas_r12_token_begin(&s,token));
        for(j=0;j<i;j++)assert(atlas_r12_token_byte(&s,token,(unsigned char)token[j])==ATLAS_R12_WAIT);
        assert(atlas_r12_token_byte(&s,token,'X')==ATLAS_R12_REJECT);
        assert(atlas_r12_token_byte(&s,token,(unsigned char)token[i])==ATLAS_R12_REJECT);
        assert(!atlas_r12_boot_receipt_make(bad,&s,token,ATLAS_R12_BOOT_REQUIRED,2,7));tests++;
    }
    for(i=0;i<ATLAS_R12_BOOT_REQUIRED+1;i++)if(i!=ATLAS_R12_BOOT_REQUIRED){
        memset(&s,0,sizeof s);ready(&s);
        assert(!atlas_r12_boot_receipt_make(bad,&s,token,i,2,7));tests++;
    }
    memset(&s,0,sizeof s);ready(&s);assert(!atlas_r12_boot_receipt_make(bad,&s,token,ATLAS_R12_BOOT_REQUIRED,0,7));tests++;
    memset(&s,0,sizeof s);ready(&s);assert(!atlas_r12_boot_receipt_make(bad,&s,token,ATLAS_R12_BOOT_REQUIRED,2,6));tests++;
    memset(&s,0,sizeof s);assert(!atlas_r12_token_begin(&s,"0000000000000000"));tests++;
    memset(&s,0,sizeof s);assert(!atlas_r12_token_begin(&s,"278a4E6C98B1DF30"));tests++;
    memset(&s,0,sizeof s);assert(atlas_r12_token_begin(&s,token));atlas_r12_token_expire(&s);
    assert(atlas_r12_token_byte(&s,token,token[0])==ATLAS_R12_REJECT);tests++;
    memset(&s,0,sizeof s);assert(atlas_r12_token_begin(&s,token));assert(atlas_r12_token_byte(&s,token,'\n')==ATLAS_R12_REJECT);tests++;
    memset(&s,0,sizeof s);assert(atlas_r12_token_begin(&s,token));assert(atlas_r12_token_byte(&s,"A78A4E6C98B1DF30",'2')==ATLAS_R12_REJECT);tests++;
    memset(&s,0,sizeof s);assert(atlas_r12_token_begin(&s,token));assert(!atlas_r12_boot_receipt_make(bad,&s,token,ATLAS_R12_BOOT_REQUIRED,2,7));tests++;
    printf("PASS %u boot-receipt/token cases, no external authority\n",tests);
}
