#include "atlas_native_office_selection.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
struct atlas_office_selection {
    atlas_store *store;
    atlas_office_selection_source source;
    uint64_t boot,generation;
    uint32_t last_serial;
    bool active,dead,busy;
    atlas_office_selection_view view;
};
static bool same_receipt(const atlas_fwr_receipt *a,const atlas_fwr_receipt *b)
{
    return a->generation==b->generation&&a->sectors==b->sectors&&
        !memcmp(a->image_name,b->image_name,58)&&!memcmp(a->digest,b->digest,32);
}
static bool valid_notice(const atlas_office_selection *s,const atlas_office_intent_notice *n)
{
    return n->boot==s->boot&&n->generation==s->generation&&n->owner&&n->serial&&
        n->profile>=1&&n->profile<=3&&(n->mode==1||n->mode==2)&&n->bank<=1&&n->save<=1;
}
static bool same_notice(const atlas_office_intent_notice *a,const atlas_office_intent_notice *b)
{
    return a->boot==b->boot&&a->generation==b->generation&&a->serial==b->serial&&
        a->owner==b->owner&&a->key_sequence==b->key_sequence&&a->profile==b->profile&&
        a->mode==b->mode&&a->bank==b->bank&&a->save==b->save;
}
static bool name_ok(const char *name,uint8_t profile,char out[17])
{
    memset(out,0,17);if(!name)return false;
    unsigned i=0;
    while(i<17&&name[i]){
        unsigned char ch=(unsigned char)name[i];
        if(!((ch>='A'&&ch<='Z')||(ch>='0'&&ch<='9')||(i&&(ch=='.'||ch=='_'||ch=='-'))))return false;
        if(i==16)return false;
        out[i++]=(char)ch;
    }
    return i>=5&&i<=16&&!memcmp(out+i-4,profile==1?".ASH":".ADB",4);
}
static void clear(atlas_office_selection *s){s->active=false;memset(&s->view,0,sizeof s->view);}
static uint16_t proof(atlas_office_selection *s,const atlas_office_intent_notice *expected)
{
    atlas_office_intent_notice x={0};
    int r=s->source.observe(s->source.context,expected->serial,&x);
    if(r==ATLAS_INTENT_NONE)return FWR_STALE_GRANT;
    if(r!=ATLAS_INTENT_OBSERVED||!valid_notice(s,&x)||!same_notice(&x,expected)){
        s->dead=true;return FWR_STALE_GRANT;
    }
    return FWR_OK;
}
static uint16_t catalog(atlas_office_selection *s,const atlas_fwr_receipt *receipt,uint8_t profile,atlas_office_selection_view *out)
{
    atlas_fwr_catalog *cat=calloc(1,sizeof *cat);if(!cat)return FWR_ALLOC;
    uint16_t r=atlas_store_catalog(s->store,receipt,cat);
    if(r==FWR_OK){
        if(!same_receipt(receipt,&cat->observed)||cat->count>ATLAS_FWR_MAX_FILES)r=FWR_BAD_RECEIPT;
        else{
            out->count=0;out->receipt=cat->observed;memset(out->names,0,sizeof out->names);
            for(unsigned i=0;i<cat->count;i++){
                char name[17];if(name_ok(cat->names[i],profile,name))memcpy(out->names[out->count++],name,17);
            }
        }
    }
    free(cat);return r;
}
atlas_office_selection *atlas_office_selection_create(atlas_store *store,const atlas_office_selection_source *source,uint64_t boot,uint64_t generation)
{
    if(!store||!source||!source->observe||!boot||!generation)return NULL;
    atlas_office_selection *s=calloc(1,sizeof *s);if(!s)return NULL;
    s->store=store;s->source=*source;s->boot=boot;s->generation=generation;return s;
}
uint16_t atlas_office_selection_begin(atlas_office_selection *s,const atlas_fwr_receipt *receipt,atlas_office_selection_view *out)
{
    if(!out)return FWR_INVALID_REQUEST;
    memset(out,0,sizeof *out);
    if(!s||!receipt||s->busy||s->dead)return FWR_STALE_GRANT;
    if(s->active)return FWR_BUSY;
    s->busy=true;atlas_office_intent_notice n={0};
    int r=s->source.observe(s->source.context,0,&n);uint16_t code=FWR_STALE_GRANT;
    if(r==ATLAS_INTENT_NONE)goto done;
    if(r!=ATLAS_INTENT_OBSERVED||!valid_notice(s,&n)){s->dead=true;goto done;}
    if(n.serial<=s->last_serial)goto done;
    s->last_serial=n.serial;s->view.notice=n;
    code=catalog(s,receipt,n.profile,&s->view);if(code!=FWR_OK)goto done;
    code=proof(s,&n);
    if(code==FWR_OK){s->active=true;*out=s->view;}
done:
    if(code!=FWR_OK)clear(s);
    s->busy=false;return code;
}
static void le16(uint8_t *b,unsigned i,uint16_t word)
{
    b[2u*i]=(uint8_t)word;b[2u*i+1]=(uint8_t)(word>>8);
}
static uint16_t rd16(const uint8_t *b,unsigned i)
{
    return (uint16_t)(b[2u*i]|((uint16_t)b[2u*i+1]<<8));
}
static void page_encode(const atlas_office_selection_view *v,uint16_t first,uint8_t out[ATLAS_OFFICE_DIALOG_BYTES])
{
    const atlas_office_intent_notice *n=&v->notice;
    unsigned rows=v->count-first;if(rows>ATLAS_OFFICE_DIALOG_ROWS)rows=ATLAS_OFFICE_DIALOG_ROWS;
    memset(out,0,ATLAS_OFFICE_DIALOG_BYTES);
    le16(out,0,0x5044);le16(out,1,1);le16(out,2,(uint16_t)n->serial);le16(out,3,(uint16_t)(n->serial>>16));
    le16(out,4,n->owner);le16(out,5,n->profile);le16(out,6,n->mode);le16(out,7,n->bank);le16(out,8,n->save);le16(out,9,n->key_sequence);
    le16(out,10,v->count);le16(out,11,first);le16(out,12,(uint16_t)rows);
    for(unsigned i=0;i<4;i++)le16(out,13+i,(uint16_t)(v->receipt.generation>>(16u*i)));
    for(unsigned i=0;i<16;i++)le16(out,17+i,(uint16_t)(v->receipt.digest[2*i]|((uint16_t)v->receipt.digest[2*i+1]<<8)));
    le16(out,33,(uint16_t)v->receipt.sectors);le16(out,34,(uint16_t)(v->receipt.sectors>>16));
    for(unsigned i=0;i<rows;i++)for(unsigned j=0;j<17;j++)le16(out,36+17*i+j,(uint8_t)v->names[first+i][j]);
    uint16_t sum=0;for(unsigned i=0;i<ATLAS_OFFICE_DIALOG_WORDS;i++)sum=(uint16_t)(sum+rd16(out,i));
    le16(out,35,(uint16_t)(0u-sum));
}
uint16_t atlas_office_selection_page(atlas_office_selection *s,uint32_t serial,uint16_t first,void *out,size_t size)
{
    if(!out||size!=ATLAS_OFFICE_DIALOG_BYTES)return FWR_BAD_LENGTH;
    memset(out,0,size);
    if(!s||s->dead||s->busy||!s->active||s->view.notice.serial!=serial)return FWR_STALE_GRANT;
    if(first%ATLAS_OFFICE_DIALOG_ROWS||(s->view.count?first>=s->view.count:first!=0))return FWR_BAD_OFFSET;
    s->busy=true;uint16_t code=proof(s,&s->view.notice);
    if(code==FWR_OK){
        atlas_office_selection_view *fresh=calloc(1,sizeof *fresh);
        if(!fresh)code=FWR_ALLOC;
        else{
            code=catalog(s,&s->view.receipt,s->view.notice.profile,fresh);
            if(code==FWR_OK&&(fresh->count!=s->view.count||memcmp(fresh->names,s->view.names,sizeof fresh->names)))code=FWR_STALE_GENERATION;
            free(fresh);
        }
    }
    if(code==FWR_OK)code=proof(s,&s->view.notice);
    if(code==FWR_OK)page_encode(&s->view,first,out);
    else clear(s);
    s->busy=false;return code;
}
uint16_t atlas_office_selection_choose(atlas_office_selection *s,uint32_t serial,const char *name,int replace,atlas_office_selection_plan *out)
{
    if(!out)return FWR_INVALID_REQUEST;
    memset(out,0,sizeof *out);
    if(!s||s->busy||s->dead||!s->active||s->view.notice.serial!=serial)return FWR_STALE_GRANT;
    char typed[17];
    if(!name_ok(name,s->view.notice.profile,typed))return FWR_BAD_NAME;
    if(replace!=0&&replace!=1)return FWR_BAD_REPLACE;
    s->busy=true;uint16_t code=proof(s,&s->view.notice);
    if(code!=FWR_OK)goto revoke;
    atlas_office_selection_view *fresh=calloc(1,sizeof *fresh);
    if(!fresh){code=FWR_ALLOC;goto revoke;}
    code=catalog(s,&s->view.receipt,s->view.notice.profile,fresh);
    if(code==FWR_OK&&(fresh->count!=s->view.count||memcmp(fresh->names,s->view.names,sizeof fresh->names)))code=FWR_STALE_GENERATION;
    free(fresh);if(code!=FWR_OK)goto revoke;
    code=proof(s,&s->view.notice);if(code!=FWR_OK)goto revoke;
    bool exists=false;
    for(unsigned i=0;i<s->view.count;i++)if(!strcmp(s->view.names[i],typed))exists=true;
    if(!s->view.notice.save){
        if(replace){code=FWR_BAD_REPLACE;goto retry_choice;}
        if(!exists){code=FWR_ACCESS;goto retry_choice;}
    }else{
        if(exists&&!replace){code=FWR_EXISTS;goto retry_choice;}
        if(!exists&&replace){code=FWR_BAD_REPLACE;goto retry_choice;}
    }
    out->notice=s->view.notice;out->receipt=s->view.receipt;memcpy(out->name,typed,17);out->replace=(uint8_t)replace;
revoke:
    clear(s);
retry_choice:
    s->busy=false;return code;
}
uint16_t atlas_office_selection_cancel(atlas_office_selection *s,uint32_t serial)
{
    if(!s||s->busy||!s->active||s->view.notice.serial!=serial)return FWR_STALE_GRANT;
    clear(s);return FWR_OK;
}
void atlas_office_selection_destroy(atlas_office_selection *s){if(s){clear(s);free(s);}}
