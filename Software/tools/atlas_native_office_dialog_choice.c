#include "atlas_native_office_dialog_choice.h"
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
struct atlas_office_dialog_choice {
    atlas_office_selection *selection;
    atlas_office_dialog_choice_source source;
    uint32_t serial,ticket,last_serial,last_ticket;
    uint8_t page[ATLAS_OFFICE_DIALOG_BYTES];
    bool active,dead,busy;
};
static uint16_t word(const uint8_t *b,unsigned i){return (uint16_t)(b[2u*i]|((uint16_t)b[2u*i+1]<<8));}
static void clear(atlas_office_dialog_choice *c){c->active=false;memset(c->page,0,sizeof c->page);}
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
void atlas_office_dialog_choice_destroy(atlas_office_dialog_choice *c)
{
    if(c){if(c->active)(void)atlas_office_selection_cancel(c->selection,c->serial);clear(c);free(c);}
}
