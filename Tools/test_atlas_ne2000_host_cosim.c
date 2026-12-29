// Production driver through actual protected RTL; controlled wire peer.
#include "atlas_ne2000_host_driver.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define EQ(a,b) do { assert((a)==(b)); checks++; } while(0)
static unsigned checks, reads, writes;
static bool lose;
static unsigned control_to_lose;
static unsigned exchange(unsigned op,unsigned reg,uint32_t value,uint32_t *data){
    unsigned err;printf("%x %x %x\n",op,reg,value);fflush(stdout);
    int n=scanf("%u %x",&err,data);EQ(n,2);EQ(err<=1,true);return err;
}
static atlas_ne_bus_result callback(void*ctx,bool write,uint8_t off,uint32_t w,uint32_t*r){
    (void)ctx;if(write)writes++;else reads++;
    unsigned err=exchange(write,off,w,r);
    if(lose&&write&&off==0&&w==control_to_lose){EQ(err,0);lose=false;return ATLAS_NE_BUS_UNCERTAIN;}
    return err?ATLAS_NE_BUS_REFUSED:ATLAS_NE_BUS_OK;
}
static unsigned ctl(unsigned op,unsigned a){uint32_t r;EQ(exchange(op,a,0,&r),0);return r;}
static void counters(unsigned take,unsigned retire){EQ(ctl(4,0),take);EQ(ctl(4,1),retire);EQ(ctl(4,2),ctl(4,3));}
static void packet(atlas_ne_bus*b){
    atlas_ne_packet_request q={.data=0x12345678,.index=0x9abc,.op=13,.token=UINT64_C(0x0123456789abcdef),.session=UINT64_C(0xfedcba9876543210),.lane=5};
    atlas_ne_packet_view v={0};EQ(atlas_ne_probe(b,false),ATLAS_NE_OK);EQ(atlas_ne_packet_capture(b,&v),ATLAS_NE_OK);
    EQ(v.state,0);EQ(v.has_request,false);counters(0,0);
    // Wrong session rejected, no wire take. Exact commit response lost,
    // a successor must capture, not automatically submit a duplicate.
    q.session--;EQ(atlas_ne_packet_submit(b,&q),ATLAS_NE_REFUSED);q.session++;
    lose=true;control_to_lose=2;EQ(atlas_ne_packet_submit(b,&q),ATLAS_NE_UNCERTAIN);EQ(lose,false);counters(1,0);
    ctl(3,0);EQ(atlas_ne_packet_capture(b,&v),ATLAS_NE_OK);EQ(v.state,1);EQ(v.response_valid,false);
    EQ(v.request.token,q.token);EQ(v.request.data,q.data);EQ(v.request.session,q.session);EQ(v.request.op,q.op);EQ(v.request.index,q.index);EQ(v.request.lane,q.lane);
    EQ(atlas_ne_packet_submit(b,&q),ATLAS_NE_REFUSED);counters(1,0);
    ctl(2,0);EQ(atlas_ne_packet_capture(b,&v),ATLAS_NE_OK);EQ(v.state,2);EQ(v.response_valid,true);
    EQ(v.response.data,0xdeadbeefu);EQ(v.response.accepted,true);EQ(v.response.result,2);
    atlas_ne_packet_view altered=v;altered.request.data^=1;EQ(atlas_ne_packet_ack(b,&altered),ATLAS_NE_INVALID);
    ctl(3,0);counters(1,0);
    EQ(atlas_ne_packet_capture(b,&v),ATLAS_NE_OK);
    lose=true;control_to_lose=5;EQ(atlas_ne_packet_ack(b,&v),ATLAS_NE_UNCERTAIN);EQ(lose,false);counters(1,1);
    ctl(3,0);EQ(atlas_ne_packet_capture(b,&v),ATLAS_NE_OK);EQ(v.state,0);EQ(v.response_valid,true);
    EQ(atlas_ne_packet_ack(b,&v),ATLAS_NE_INVALID);counters(1,1);
    q.token++;EQ(atlas_ne_packet_submit(b,&q),ATLAS_NE_OK);ctl(2,1);
    EQ(atlas_ne_packet_capture(b,&v),ATLAS_NE_OK);EQ(v.state,3);EQ(v.response_valid,false);
    EQ(atlas_ne_packet_recover_local(b),ATLAS_NE_REFUSED);ctl(5,0);
    EQ(atlas_ne_packet_capture(b,&v),ATLAS_NE_OK);EQ(v.state,4);
    EQ(atlas_ne_packet_recover_local(b),ATLAS_NE_REFUSED);ctl(6,0);
    EQ(atlas_ne_packet_recover_local(b),ATLAS_NE_OK);EQ(atlas_ne_packet_capture(b,&v),ATLAS_NE_OK);EQ(v.state,0);
    q.session++;q.token++;EQ(atlas_ne_packet_submit(b,&q),ATLAS_NE_OK);ctl(2,0);
    EQ(atlas_ne_packet_capture(b,&v),ATLAS_NE_OK);EQ(atlas_ne_packet_ack(b,&v),ATLAS_NE_OK);counters(3,2);
}
static void admin(atlas_ne_bus*b){
    uint64_t ep=UINT64_C(0xfedcba9876543210),arg=UINT64_C(0x1122334455667788);
    atlas_ne_admin_view v={0};EQ(atlas_ne_probe(b,true),ATLAS_NE_OK);EQ(atlas_ne_admin_capture(b,&v),ATLAS_NE_OK);
    EQ(v.lifetime,UINT64_C(0x9876543210abcdef));EQ(v.generation,1);EQ(v.last_id,0);EQ(v.state,0);counters(0,0);
    EQ(atlas_ne_admin_offer(b,ep,arg,1,3),ATLAS_NE_REFUSED);
    lose=true;control_to_lose=4;EQ(atlas_ne_admin_offer(b,ep,arg,0,3),ATLAS_NE_UNCERTAIN);EQ(lose,false);counters(1,0);
    ctl(3,0);EQ(atlas_ne_admin_capture(b,&v),ATLAS_NE_OK);
    EQ(v.generation,2);EQ(v.last_id,1);EQ(v.state,2);EQ(v.response_valid,false);
    EQ(v.key.epoch,ep);EQ(v.key.id,1);EQ(v.key.argument,arg);EQ(v.key.op,3);
    EQ(atlas_ne_admin_offer(b,ep,arg,0,3),ATLAS_NE_REFUSED);counters(1,0);ctl(2,0);
    EQ(atlas_ne_admin_capture(b,&v),ATLAS_NE_OK);EQ(v.state,3);EQ(v.response_valid,true);
    EQ(v.response.next_epoch,UINT64_C(0xf00dfacebadcafe0));EQ(v.response.ticket,UINT64_C(0x3344556677889900));
    EQ(v.response.session,UINT64_C(0x4433221100aabbcc));EQ(v.response.status,0xa5);EQ(v.response.result,2);
    atlas_ne_admin_view old=v;old.key.argument^=1;old.response.key.argument^=1;
    EQ(atlas_ne_admin_retire(b,&old),ATLAS_NE_INVALID);counters(1,0);
    ctl(3,0);
    // The driver refuses a previous lease generation after a fresh capture.
    EQ(atlas_ne_admin_retire(b,&v),ATLAS_NE_INVALID);
    EQ(atlas_ne_admin_capture(b,&v),ATLAS_NE_OK);EQ(v.generation,3);
    lose=true;control_to_lose=4;EQ(atlas_ne_admin_retire(b,&v),ATLAS_NE_UNCERTAIN);EQ(lose,false);counters(1,1);
    ctl(3,0);EQ(atlas_ne_admin_capture(b,&v),ATLAS_NE_OK);EQ(v.state,0);EQ(v.last_id,1);EQ(v.response_valid,true);
    EQ(atlas_ne_admin_retire(b,&v),ATLAS_NE_INVALID);
    EQ(atlas_ne_admin_offer(b,ep,arg,0,3),ATLAS_NE_REFUSED);
    EQ(atlas_ne_admin_offer(b,ep+1,arg+1,1,4),ATLAS_NE_OK);ctl(2,0);
    EQ(atlas_ne_admin_capture(b,&v),ATLAS_NE_OK);EQ(v.key.id,2);EQ(atlas_ne_admin_retire(b,&v),ATLAS_NE_OK);counters(2,2);
}
int main(int argc,char**argv){
    EQ(argc,2);atlas_ne_bus b={.exchange=callback};
    if(!strcmp(argv[1],"packet"))packet(&b);else if(!strcmp(argv[1],"admin"))admin(&b);else return 2;
    fprintf(stderr,"PASS %s C driver + actual RTL protected adapter: %u checks, %u reads, %u writes\n",argv[1],checks,reads,writes);
    return 0;
}
