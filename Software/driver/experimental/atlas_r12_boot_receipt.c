/* MIT — portable, bounded one-boot diagnostic interlock and handoff. */
#include "atlas_r12_boot_receipt.h"
static int valid_token(const char *p)
{
    unsigned i,nonzero=0;
    if(!p)return 0;
    for(i=0;i<ATLAS_R12_TOKEN_LEN;i++){
        char c=p[i];
        if(!((c>='0'&&c<='9')||(c>='A'&&c<='F')))return 0;
        nonzero|=c!='0';
    }
    return p[ATLAS_R12_TOKEN_LEN]==0&&nonzero;
}
static int same_token(const struct atlas_r12_token_state *s,const char *p)
{
    unsigned i;
    if(!valid_token(p))return 0;
    for(i=0;i<ATLAS_R12_TOKEN_LEN;i++)if(s->expected[i]!=p[i])return 0;
    return 1;
}
int atlas_r12_token_begin(struct atlas_r12_token_state *s,const char *expected)
{
    unsigned i;
    if(!s||s->started||s->used||s->failed)return 0;
    s->started=1;
    if(!valid_token(expected)){s->failed=1;return 0;}
    for(i=0;i<ATLAS_R12_TOKEN_LEN;i++)s->expected[i]=expected[i];
    return 1;
}
enum atlas_r12_token_result atlas_r12_token_byte(struct atlas_r12_token_state *s,const char *expected,unsigned char c)
{
    if(!s||!s->started||s->failed||s->used||s->accepted)return ATLAS_R12_REJECT;
    if(!same_token(s,expected))goto fail;
    if(s->count<ATLAS_R12_TOKEN_LEN){
        if(c!=(unsigned char)s->expected[s->count])goto fail;
        s->count++;return ATLAS_R12_WAIT;
    }
    if(s->count!=ATLAS_R12_TOKEN_LEN||(c!='\r'&&c!='\n'))goto fail;
    s->accepted=1;return ATLAS_R12_ACCEPT;
fail:
    s->failed=1;return ATLAS_R12_REJECT;
}
void atlas_r12_token_expire(struct atlas_r12_token_state *s)
{
    if(s&&!s->used)s->failed=1;
}
int atlas_r12_boot_receipt_make(unsigned char *r,struct atlas_r12_token_state *s,const char *expected,
    unsigned facts,unsigned mpu,unsigned bridge)
{
    unsigned i;
    if(!r||!s||!s->started||!s->accepted||s->failed||s->used)return 0;
    s->used=1;
    if(!same_token(s,expected)||facts!=ATLAS_R12_BOOT_REQUIRED||mpu!=2u||bridge!=7u)return 0;
    for(i=0;i<ATLAS_R12_RECEIPT_LEN;i++)r[i]=0;
    r[0]='R';r[1]='1';r[2]='2';r[3]='B';r[4]=1;r[5]=(unsigned char)facts;
    for(i=0;i<ATLAS_R12_TOKEN_LEN;i++)r[i+8]=(unsigned char)expected[i];
    r[27]=(unsigned char)mpu;r[31]=(unsigned char)bridge;
    return 1;
}
int atlas_r12_boot_receipt_validate(const unsigned char *r,const char *expected)
{
    unsigned i;
    if(!r||!valid_token(expected)||r[0]!='R'||r[1]!='1'||r[2]!='2'||r[3]!='B'||
       r[4]!=1u||r[5]!=ATLAS_R12_BOOT_REQUIRED||r[6]||r[7])return 0;
    for(i=0;i<ATLAS_R12_TOKEN_LEN;i++)if(r[i+8]!=(unsigned char)expected[i])return 0;
    return !r[24]&&!r[25]&&!r[26]&&r[27]==2u&&!r[28]&&!r[29]&&!r[30]&&r[31]==7u;
}
