#include "atlas_native_office_dialog_choice.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
struct atlas_office_dialog_choice {
    atlas_office_selection *selection;
    atlas_office_dialog_choice_source source;
    uint32_t serial,ticket,last_serial,last_ticket,last_confirm;
    atlas_office_save_confirmation_source confirmation;
    atlas_office_dialog_result held_result;
    bool awaiting_confirm;
    uint8_t page[ATLAS_OFFICE_DIALOG_BYTES];
    bool active,dead,busy;
};
static uint16_t word(const uint8_t *b,unsigned i){return (uint16_t)(b[2u*i]|((uint16_t)b[2u*i+1]<<8));}
static void clear(atlas_office_dialog_choice *c){c->active=false;c->awaiting_confirm=false;memset(&c->held_result,0,sizeof c->held_result);memset(c->page,0,sizeof c->page);}
static bool same(const atlas_office_dialog_result *a,const atlas_office_dialog_result *b)
{
    return a->serial==b->serial&&a->ticket==b->ticket&&a->owner==b->owner&&a->index==b->index&&
        a->profile==b->profile&&a->mode==b->mode&&a->bank==b->bank&&a->save==b->save&&a->canceled==b->canceled;
}
static bool matches(const atlas_office_dialog_choice *c,const atlas_office_dialog_result *r)
{
    const uint8_t *p=c->page;
    return r->serial==c->serial&&r->ticket==c->ticket&&r->owner==word(p,4)&&r->profile==word(p,5)&&
        r->mode==word(p,6)&&r->bank==word(p,7)&&r->save==word(p,8)&&r->canceled<=1&&
        (r->canceled?r->index==511:(r->index>=word(p,11)&&r->index<(unsigned)word(p,11)+word(p,12)));
}
atlas_office_dialog_choice *atlas_office_dialog_choice_create(atlas_office_selection *s,const atlas_office_dialog_choice_source *source)
{
    if(!s||!source||!source->observe)return NULL;
    atlas_office_dialog_choice *c=calloc(1,sizeof *c);if(!c)return NULL;
    c->selection=s;c->source=*source;return c;
}
uint16_t atlas_office_dialog_choice_issue(atlas_office_dialog_choice *c,uint32_t serial,uint32_t ticket,uint16_t first,void *out,size_t size)
{
    if(!out||size!=ATLAS_OFFICE_DIALOG_BYTES)return FWR_BAD_LENGTH;
    memset(out,0,size);
    if(!c||c->dead||c->busy||!serial||!ticket)return FWR_STALE_GRANT;
    if(c->active)return FWR_BUSY;
    if(serial<=c->last_serial||ticket<=c->last_ticket)return FWR_STALE_GRANT;
    c->busy=true;
    uint16_t code=atlas_office_selection_page(c->selection,serial,first,c->page,sizeof c->page);
    if(code==FWR_OK){
        c->serial=c->last_serial=serial;c->ticket=c->last_ticket=ticket;c->active=true;
        memcpy(out,c->page,size);
    }else clear(c);
    c->busy=false;return code;
}
uint16_t atlas_office_dialog_choice_resolve(atlas_office_dialog_choice *c,uint32_t serial,uint32_t ticket,atlas_office_selection_plan *out)
{
    if(!out)return FWR_INVALID_REQUEST;
    memset(out,0,sizeof *out);
    if(!c||c->dead||c->busy||!c->active||c->serial!=serial||c->ticket!=ticket)return FWR_STALE_GRANT;
    c->busy=true;
    atlas_office_dialog_result a={0},b={0};
    int rc=c->source.observe(c->source.context,serial,ticket,&a);
    uint16_t code=FWR_STALE_GRANT;
    if(rc==0){c->busy=false;return FWR_INCOMPLETE;}
    if(rc!=1||!matches(c,&a)||c->source.observe(c->source.context,serial,ticket,&b)!=1||
       !matches(c,&b)||!same(&a,&b)){c->dead=true;goto revoke;}
    if(a.canceled){
        code=atlas_office_selection_cancel(c->selection,serial);
        clear(c);c->busy=false;return code==FWR_OK?FWR_ABORTED:code;
    }
    // Derive name solely from the exact issued page, never from a guest
    // text pointer or result. Current broker revalidates receipt/catalog.
    unsigned slot=(unsigned)a.index-word(c->page,11);
    char name[17]={0};
    for(unsigned i=0;i<17;i++){
        uint16_t ch=word(c->page,36+17*slot+i);
        if(ch>127){c->dead=true;goto revoke;}
        name[i]=(char)ch;
    }
    if(name[16]){c->dead=true;goto revoke;}
    code=atlas_office_selection_choose(c->selection,serial,name,0,out);
    // Existing SAVE row returns EXISTS; never pass replace=1 on an
    // ordinary Enter decision. A later explicit confirm needs a new
    // independently designed and validated authority path.
    if(code==FWR_OK&&a.save){memset(out,0,sizeof *out);code=FWR_BAD_REPLACE;}
revoke:
    if(code!=FWR_OK)(void)atlas_office_selection_cancel(c->selection,serial);
    clear(c);c->busy=false;return code;
}
atlas_office_dialog_choice *atlas_office_dialog_choice_create_with_confirmation(atlas_office_selection *s,
    const atlas_office_dialog_choice_source *src,const atlas_office_save_confirmation_source *confirm)
{
    if(!confirm||!confirm->observe)return NULL;
    atlas_office_dialog_choice *c=atlas_office_dialog_choice_create(s,src);
    if(c)c->confirmation=*confirm;
    return c;
}
static bool confirmed(const atlas_office_dialog_choice *c,const atlas_office_dialog_result *r,
    const char name[17],const atlas_office_save_confirmation *a)
{
    return same(r,&a->selection)&&a->nonce&&a->nonce>c->last_confirm&&
      a->key_sequence>word(c->page,9)&&a->approved<=1&&!memcmp(a->name,name,17);
}
static bool confirmation_same(const atlas_office_save_confirmation *a,const atlas_office_save_confirmation *b)
{
    return same(&a->selection,&b->selection)&&a->nonce==b->nonce&&a->key_sequence==b->key_sequence&&
      a->approved==b->approved&&!memcmp(a->name,b->name,17);
}
static bool matches_save(const atlas_office_dialog_choice *c,const atlas_office_dialog_result *r,bool new_file)
{
    if(!new_file)return matches(c,r);
    const uint8_t *p=c->page;
    return r->serial==c->serial&&r->ticket==c->ticket&&r->owner==word(p,4)&&r->profile==word(p,5)&&
        r->mode==word(p,6)&&r->bank==word(p,7)&&word(p,8)==1&&r->save==1&&!r->canceled&&r->index==ATLAS_OFFICE_SAVE_NEW_TARGET;
}
static bool padded_name(const char name[17])
{
    bool ended=false;
    for(unsigned i=0;i<17;i++){
        if(!name[i])ended=true;
        else if(ended)return false;
    }
    return ended;
}
static uint16_t resolve_save(atlas_office_dialog_choice *c,uint32_t serial,uint32_t ticket,atlas_office_selection_plan *out,bool new_file)
{
    if(!out)return FWR_INVALID_REQUEST;
    memset(out,0,sizeof *out);
    if(!c||c->dead||c->busy||!c->active||c->serial!=serial||c->ticket!=ticket)return FWR_STALE_GRANT;
    if(!c->confirmation.observe)return FWR_INVALID_REQUEST;
    c->busy=true;uint16_t code=FWR_STALE_GRANT;
    atlas_office_dialog_result a={0},b={0},after={0};
    atlas_office_save_confirmation x={0},y={0};
    int rc=c->source.observe(c->source.context,serial,ticket,&a);
    if(rc==0&&!c->awaiting_confirm){c->busy=false;return FWR_INCOMPLETE;}
    if(rc!=1||!matches_save(c,&a,new_file)||c->source.observe(c->source.context,serial,ticket,&b)!=1||
      !matches_save(c,&b,new_file)||!same(&a,&b)||(c->awaiting_confirm&&!same(&a,&c->held_result)))goto fault;
    if(a.canceled){code=FWR_ABORTED;goto terminal;}
    if(!a.save){code=FWR_BAD_REPLACE;goto terminal;}
    c->held_result=a;c->awaiting_confirm=true;
    char name[17]={0};
    if(!new_file){
        unsigned slot=(unsigned)a.index-word(c->page,11);
        for(unsigned i=0;i<17;i++){
            uint16_t ch=word(c->page,36+17*slot+i);
            if(ch>127)goto fault;
            name[i]=(char)ch;
        }
        if(!name[0]||name[16])goto fault;
    }
    rc=c->confirmation.observe(c->confirmation.context,serial,ticket,&x);
    if(rc==0){c->busy=false;return FWR_INCOMPLETE;}
    if(rc!=1)goto fault;
    if(new_file){
        if(!padded_name(x.name))goto fault;
        memcpy(name,x.name,sizeof name);
    }
    if(!confirmed(c,&a,name,&x)||c->confirmation.observe(c->confirmation.context,serial,ticket,&y)!=1||
       !confirmed(c,&a,name,&y)||!confirmation_same(&x,&y)||
       c->source.observe(c->source.context,serial,ticket,&after)!=1||!matches_save(c,&after,new_file)||!same(&after,&a))goto fault;
    c->last_confirm=x.nonce;
    if(!x.approved){code=FWR_ABORTED;goto terminal;}
    // Current guarded broker still independently checks exact notice,
    // current catalog and receipt. No storage authorization is created.
    code=atlas_office_selection_choose(c->selection,serial,name,new_file?0:1,out);
    goto terminal;
fault:
    c->dead=true;
terminal:
    if(code!=FWR_OK)(void)atlas_office_selection_cancel(c->selection,serial);
    clear(c);c->busy=false;return code;
}
uint16_t atlas_office_dialog_choice_resolve_overwrite(atlas_office_dialog_choice *c,uint32_t serial,uint32_t ticket,atlas_office_selection_plan *out)
{return resolve_save(c,serial,ticket,out,false);}
uint16_t atlas_office_dialog_choice_resolve_new_save(atlas_office_dialog_choice *c,uint32_t serial,uint32_t ticket,atlas_office_selection_plan *out)
{return resolve_save(c,serial,ticket,out,true);}
void atlas_office_dialog_choice_destroy(atlas_office_dialog_choice *c)
{
    if(c){if(c->active)(void)atlas_office_selection_cancel(c->selection,c->serial);clear(c);free(c);}
}
