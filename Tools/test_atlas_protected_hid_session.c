/* One serialized protected loader, manager, HID, heartbeat and shutdown.
 * Synthetic ioctl/selected source fixture; no real target or input access. */
#define ATLAS_ATB2_PROTECTED_FIXTURE_ONLY
#include "test_atlas_atb2_protected_loader.c"
#include "../Software/tools/atlas_protected_hid_session.h"
enum scenario { OK, BAD_PIN, MANAGER_DENIED, NEVER_READY, SOURCE_FAIL, LOST_KEY, CLOCK_BACK, STARVED, SOURCE_LOST, STOP_FAIL };
struct test_session {
 struct fixture f;
 enum scenario scenario;
 bool manager,ready,staged;unsigned staged_word;uint32_t payload,seq,last,result,keyboard,mouse;
 unsigned opens,polls,closes,stops,manager_starts,manager_stops,go,after_revoke,waits;
 uint64_t now;
 atlas_keyboard_emit key;atlas_protected_mouse_emit pointer;void *emit_ctx;
};
static int session_ioctl(void *context,unsigned long op,void *arg,size_t size)
{
 struct test_session *t=context;struct fixture *f=&t->f;
 if(f->revoked){t->after_revoke++;return -1;}
 if(op!=ATLAS_KIO_READ&&op!=ATLAS_KIO_WRITE)return invoke(f,op,arg,size);
 struct atlas_kio_word *w=arg;
 if(w->port!=ATLAS_KIO_AFSM)return invoke(f,op,arg,size);
 if(op==ATLAS_KIO_READ&&w->word>=23){
   switch(w->word){
    case 23:w->value=0x35444948u;break;
    case 24:w->value=(t->ready?1u:0)|(t->staged?4u:0);break;
    case 28:w->value=t->seq;break;case 29:w->value=t->last;break;case 30:w->value=t->result;break;
    default:assert(0);
   }return 0;
 }
 if(op==ATLAS_KIO_WRITE&&w->word>=25){
  assert(t->manager&&t->ready);
  if(w->word==25||w->word==26){assert(!t->staged);t->staged=true;t->staged_word=w->word;t->payload=w->value;return 0;}
  assert(w->word==27&&t->staged&&w->value>>8==t->seq&&(w->value&255u)==t->staged_word-24);
  t->go++;t->staged=false;t->last=t->seq++;t->result=1;
  if(t->staged_word==25){t->keyboard=t->payload;if(t->scenario==LOST_KEY)return -1;}
  else t->mouse=t->payload;
  return 0;
 }
 if(op==ATLAS_KIO_READ&&w->word==2){int r=invoke(f,op,arg,size);if(t->manager)w->value|=0x8040;return r;}
 if(op==ATLAS_KIO_WRITE&&w->word==9){
  unsigned cmd=w->value&255u;
  if(cmd==3||cmd==6){
   assert(w->value>>8==f->afsm_seq&&f->b.run_seen);
   if(cmd==3){t->manager_starts++;if(t->scenario==MANAGER_DENIED)return -1;t->manager=true;t->ready=t->scenario!=NEVER_READY;t->seq=1;}
   else {assert(t->manager);t->manager_stops++;t->manager=false;t->ready=false;}
   f->afsm_seq++;return 0;
  }
 }
 return invoke(f,op,arg,size);
}
static int ms(void *p,uint64_t *v){struct test_session*t=p;*v=t->now;return 0;}
static int wait_ms(void *p,unsigned n){struct test_session*t=p;assert(n<=20);t->now+=n;t->waits++;return 0;}
static int stop(void *p){struct test_session*t=p;t->stops++;if(t->scenario==STOP_FAIL&&t->polls)return -1;return t->polls>=2;}
static int open_sources(void *p,atlas_keyboard_emit key,atlas_protected_mouse_emit pointer,void *ctx)
{
 struct test_session*t=p;assert(t->ready&&t->manager);t->opens++;t->key=key;t->pointer=pointer;t->emit_ctx=ctx;
 if(t->scenario==SOURCE_FAIL)return -1;
 if(key(ctx,65))return -1;
 return pointer(ctx,100,200,0x8001);
}
static int poll_sources(void *p)
{
 struct test_session*t=p;t->polls++;
 if(t->scenario==CLOCK_BACK)t->now=0;
 else if(t->scenario==STARVED)t->now+=2000;
 else t->now+=150;
 if(t->scenario==SOURCE_LOST)return -1;
 return t->key(t->emit_ctx,66);
}
static int close_sources(void *p)
{
 struct test_session*t=p;t->closes++;
 if(t->key){(void)t->key(t->emit_ctx,0);(void)t->pointer(t->emit_ctx,0,0,0);}
 return 0;
}
static atlas_kio_client *setup_session(struct test_session*t,enum scenario scenario)
{
 memset(t,0,sizeof *t);t->scenario=scenario;t->now=1000;t->f.afsm_seq=1;t->f.afsm_version=5;
 struct atlas_kio_expected p;memset(p.kernel_boot,1,16);memset(p.bitstream,2,32);memset(p.qsys_map,3,32);
 t->f.receipt.event=4;memcpy(t->f.receipt.kernel_boot,p.kernel_boot,16);memcpy(t->f.receipt.bitstream,p.bitstream,32);
 memcpy(t->f.receipt.qsys_map,p.qsys_map,32);memset(t->f.receipt.exclusive_session,5,16);
 atlas_kio_client *c=NULL;assert(!atlas_kio_client_create(session_ioctl,t,&p,&c)&&c);return c;
}
int main(void)
{
 struct test_session*t=malloc(sizeof *t);uint8_t *image=calloc(ATLAS_ATB2_WORDS,2),pin[32];unsigned len;
 assert(t&&image&&EVP_Digest(image,2u*ATLAS_ATB2_WORDS,pin,&len,EVP_sha256(),NULL)==1&&len==32);
 for(enum scenario s=OK;s<=STOP_FAIL;s++){
   atlas_kio_client*c=setup_session(t,s);
   atlas_hid_session_ops ops={t,ms,wait_ms,stop,open_sources,poll_sources,close_sources};
   if(s==BAD_PIN)pin[0]^=1;
   enum atlas_hid_session_result r=atlas_protected_hid_session_run(c,image,2u*ATLAS_ATB2_WORDS,pin,&ops);
   if(s==BAD_PIN){pin[0]^=1;assert(r==ATLAS_HID_SESSION_BAD_INPUT&&!t->f.revoked&&!t->f.afsm_claims&&!t->opens);}
   else {
    assert(t->f.b.go==180228&&t->f.revoked==1&&t->after_revoke==0&&t->manager_starts==1);
    if(s==OK)assert(r==ATLAS_HID_SESSION_SHUTDOWN_REQUESTED&&t->opens==1&&t->polls==2&&t->closes==1&&t->manager_stops==1&&t->keyboard==0&&t->mouse==0xa6000000u&&t->f.afsm_heartbeats>1000);
    else {assert(r==ATLAS_HID_SESSION_FAILURE_REVOKE_REQUESTED&&t->manager_stops==0);
     if(s==MANAGER_DENIED||s==NEVER_READY)assert(t->opens==0&&t->closes==0&&t->go==0);
     else {assert(t->opens==1&&t->closes==1);if(s==LOST_KEY)assert(t->go==1&&t->polls==0);if(s==CLOCK_BACK||s==STARVED)assert(t->go==2&&t->polls==1);}
    }
   }
   atlas_kio_client_destroy(c);assert(t->f.revoked==1);printf("PASS lifecycle case %u\n",s);
 }
 free(image);free(t);puts("PASS 10 protected HID lifecycle cases, exact loader and typed manager/HID/shutdown; synthetic only");return 0;
}
