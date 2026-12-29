// Production host driver across both actual NIC adapters, three clocks,
// RX/TX and guest ports; no live I/O, fixture-only authority/proof.
#include "atlas_ne2000_host_driver.h"
#include "atlas_ne2000_packet_runner.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define EQ(a,b) do { assert((a)==(b)); checks++; } while(0)
static unsigned checks, reads, writes, frames, txbytes, commands;
static bool lose;
static unsigned runner_steps,runner_submit_uncertain,runner_ack_uncertain;
/* Test-only owner identity; external supervisor must establish real lifetime. */
static uint64_t runner_generation=UINT64_C(0x100000005);
static unsigned control_to_lose;
static atlas_ne_bus_result exchange(unsigned op,unsigned reg,uint32_t value,uint32_t *data){
    unsigned err;printf("%x %x %x\n",op,reg,value);fflush(stdout);
    int n=scanf("%u %x",&err,data);EQ(n,2);EQ(err<=1,true);
    return err?ATLAS_NE_BUS_REFUSED:ATLAS_NE_BUS_OK;
}
static atlas_ne_bus_result callback(void*ctx,bool write,uint8_t off,uint32_t w,uint32_t*r){
    unsigned admin=*(unsigned*)ctx, op=admin*2+(unsigned)write;
    if(write)writes++;else reads++;
    atlas_ne_bus_result err=exchange(op,off,w,r);
    if(lose&&write&&off==0&&w==control_to_lose){EQ(err,ATLAS_NE_BUS_OK);lose=false;return ATLAS_NE_BUS_UNCERTAIN;}
    return err;
}
static uint32_t ctl(unsigned op,unsigned a,uint32_t d){uint32_t r;EQ(exchange(op,a,d,&r),ATLAS_NE_BUS_OK);return r;}
static unsigned is_admin=1,is_packet=0;
static atlas_ne_bus ab={.context=&is_admin,.exchange=callback},pb={.context=&is_packet,.exchange=callback};
static uint64_t epoch,last,session=UINT64_C(0x100000001);
static uint64_t tokens[5]={UINT64_C(0x100000000),UINT64_C(0x200000000),UINT64_C(0x300000000),UINT64_C(0x400000000),UINT64_C(0x500000000)};
static atlas_ne_admin_view av;
static void admin(unsigned op,uint64_t arg,unsigned result,bool uncertain){
    if(uncertain){lose=true;control_to_lose=4;}
    EQ(atlas_ne_admin_offer(&ab,epoch,arg,last,op),uncertain?ATLAS_NE_UNCERTAIN:ATLAS_NE_OK);
    if(uncertain){EQ(lose,false);ctl(6,1,0);}
    for(unsigned n=0;;n++){
        EQ(atlas_ne_admin_capture(&ab,&av),ATLAS_NE_OK);EQ(av.last_id,last+1);
        EQ(av.key.id,last+1);EQ(av.key.epoch,epoch);EQ(av.key.argument,arg);EQ(av.key.op,op);
        if(av.state==3)break;
        EQ(av.state==1||av.state==2,true);assert(n<100);
    }
    EQ(av.response.result,result);epoch=av.response.next_epoch;last=av.last_id;
    EQ(atlas_ne_admin_retire(&ab,&av),ATLAS_NE_OK);commands++;
}
static atlas_ne_packet_view packet_hold(unsigned lane,uint64_t token,unsigned op,unsigned idx,uint32_t data,bool uncertain){
    atlas_ne_packet_request q={.data=data,.index=(uint16_t)idx,.op=(uint8_t)op,.token=token,.session=session,.lane=(uint8_t)lane};
    if(uncertain){lose=true;control_to_lose=2;}
    EQ(atlas_ne_packet_submit(&pb,&q),uncertain?ATLAS_NE_UNCERTAIN:ATLAS_NE_OK);
    if(uncertain){EQ(lose,false);ctl(6,0,0);}
    atlas_ne_packet_view v;
    for(unsigned n=0;;n++){
        EQ(atlas_ne_packet_capture(&pb,&v),ATLAS_NE_OK);
        EQ(v.has_request,true);EQ(v.request.data,data);EQ(v.request.index,idx);EQ(v.request.op,op);
        EQ(v.request.session,session);EQ(v.request.lane,lane);EQ(v.request.token,token);
        if(v.state==2)break;
        EQ(v.state,1);assert(n<100);
    }
    EQ(v.response_valid,true);return v;
}
static atlas_ne_packet_view packet_ex(unsigned lane,uint64_t token,unsigned op,unsigned idx,uint32_t data,
                                        bool uncertain_submit,bool uncertain_ack){
    atlas_ne_packet_request q={.data=data,.index=(uint16_t)idx,.op=(uint8_t)op,.token=token,.session=session,.lane=(uint8_t)lane};
    atlas_ne_packet_runner r={0};const uint64_t generation=runner_generation;
    EQ(atlas_ne_runner_begin(&r,generation,session,&q,100),true);
    if(uncertain_submit){lose=true;control_to_lose=2;}
    for(unsigned n=0;;n++){
        if(uncertain_ack&&r.state==ATLAS_NE_RUN_ACK){lose=true;control_to_lose=5;}
        atlas_ne_run_state state=atlas_ne_runner_step(&r,&pb,generation,session);runner_steps++;
        if(uncertain_submit&&state==ATLAS_NE_RUN_WAIT){EQ(lose,false);uncertain_submit=false;runner_submit_uncertain++;}
        if(state==ATLAS_NE_RUN_ACK_CHECK){EQ(lose,false);EQ(uncertain_ack,true);uncertain_ack=false;runner_ack_uncertain++;}
        if(state==ATLAS_NE_RUN_DONE)break;
        EQ(state==ATLAS_NE_RUN_WAIT||state==ATLAS_NE_RUN_ACK||state==ATLAS_NE_RUN_ACK_CHECK,true);assert(n<100);
    }
    atlas_ne_packet_response rsp;EQ(atlas_ne_runner_result(&r,&rsp),true);EQ(rsp.data,r.reply.response.data);
    return r.reply;
}
static atlas_ne_packet_view packet(unsigned lane,uint64_t token,unsigned op,unsigned idx,uint32_t data,bool uncertain){
    return packet_ex(lane,token,op,idx,data,uncertain,false);
}
static void expected(unsigned lane,uint64_t tok,unsigned op,unsigned idx,uint32_t data,bool accepted,uint32_t reply,unsigned result){
    atlas_ne_packet_view v=packet(lane,tok,op,idx,data,false);
    EQ(v.response.accepted,accepted);EQ(v.response.data,reply);EQ(v.response.result,result);
}
static void send(unsigned lane,uint32_t words[4],unsigned verdict){
    uint64_t t=++tokens[lane];expected(lane,t,0,0,0,true,0,0);
    for(unsigned i=0;i<(lane==0?4u:3u);i++)expected(lane,t,1,i,words[i],true,0,0);
    expected(lane,t,2,0,0,true,0,0);
    for(unsigned n=0;;n++){
        atlas_ne_packet_view v=packet(lane,t,8,0,0,false);
        if(v.response.accepted){EQ(v.response.result,verdict);break;}
        EQ(v.response.result,0);assert(n<1000);
    }
    expected(lane,t,3,0,0,true,0,0);
}
static void rx(unsigned op,uint64_t seq,unsigned len,unsigned idx,unsigned data,bool final,unsigned verdict){
    uint32_t w[4]={(uint32_t)seq,(uint32_t)(seq>>32),len|(idx<<16),data|((unsigned)final<<8)|(op<<9)};
    send(0,w,verdict);
}
static void tx(unsigned op,uint64_t ticket,unsigned idx,bool success){
    uint32_t w[4]={(uint32_t)ticket,(uint32_t)(ticket>>32),idx|((unsigned)success<<16)|(op<<17),0};
    send(1,w,1);
}
static void view(unsigned lane,uint32_t words[3]){
    uint64_t t=++tokens[lane];
    for(unsigned n=0;;n++){atlas_ne_packet_view v=packet(lane,t,0,0,0,false);if(v.response.accepted)break;assert(n<1000);}
    // Incomplete release is an actual NIC refusal, then full stable read.
    expected(lane,t,2,0,0,false,0,0);
    for(unsigned i=0;i<3;i++)expected(lane,t,1,i,0,true,words[i],0);
    expected(lane,t,2,0,0,true,0,0);
}
static uint8_t pattern(unsigned i){return (uint8_t)((i*73)^(i>>4)^0xa7);}
static uint8_t payload(unsigned i){
    static const uint8_t dest[6]={2,0x41,0x54,0x16,0,1};
    return i<6?dest[i]:(uint8_t)((i-6)*17+23);
}
static uint32_t crc32(void){
    uint32_t c=UINT32_MAX;
    for(unsigned i=0;i<60;i++){c^=payload(i);for(unsigned j=0;j<8;j++)c=(c>>1)^((c&1)?0xedb88320u:0);}
    return ~c;
}
int main(void){
    EQ(atlas_ne_probe(&ab,true),ATLAS_NE_OK);
    admin(0,0,2,true);EQ(epoch,2);
    ctl(4,0,0);admin(5,session,0,false);admin(0,0,0,false);EQ(av.response.session,session);
    ctl(5,(uint32_t)(session>>32),(uint32_t)session);
    admin(6,0,0,false);ctl(7,100,0);EQ(atlas_ne_probe(&pb,false),ATLAS_NE_OK);
    // Actual malformed lane reply, with lost submit acknowledgment.
    atlas_ne_packet_view v=packet(7,UINT64_C(0xabcdef),0,0xcafe,0,true);
    EQ(v.response.accepted,false);EQ(v.response.result,0);
    v=packet_ex(7,UINT64_C(0xabcdee),0,0xcafd,0,false,true);
    EQ(v.response.accepted,false);EQ(v.response.result,0);
    EQ(runner_submit_uncertain,1);EQ(runner_ack_uncertain,1);
    uint64_t seq=UINT64_C(0x1234567800000001);
    rx(0,seq,60,0,0,false,1);
    for(unsigned i=0;i<60;i++)rx(1,seq,60,i,payload(i),i==59,1);
    rx(2,seq,60,0,0,false,1);ctl(7,300,0);
    uint32_t rxview[3]={(uint32_t)seq,(uint32_t)(seq>>32),7};
    view(2,rxview);EQ(ctl(12,8,0),1);rx(4,seq,0,0,0,false,1);frames++;
    EQ(ctl(8,7,0),1);ctl(9,7,1);
    // Read header + frame + exact CRC through actual guest remote DMA.
    ctl(10,0x4600,68);uint8_t bytes[68];for(unsigned i=0;i<34;i++){
        uint32_t word=ctl(8,32|16,0);bytes[2*i]=(uint8_t)word;bytes[2*i+1]=(uint8_t)(word>>8);
    }
    EQ(bytes[0],1);EQ(bytes[1],0x47);EQ(bytes[2],64);EQ(bytes[3],0);
    for(unsigned i=0;i<60;i++)EQ(bytes[4+i],payload(i));
    uint32_t crc=crc32();for(unsigned i=0;i<4;i++)EQ(bytes[64+i],(crc>>(8*i))&255);
    // Guest starts TX. Verify real snapshot bytes via ordinary host view.
    ctl(9,0,0x26);ctl(7,300,0);uint32_t ticketview[3]={1,0,60};view(3,ticketview);
    // Change guest TX RAM afterwards; in-flight snapshot remains original.
    ctl(11,0x4000,60);for(unsigned i=0;i<30;i++)ctl(9,32|16,0x5aa5);ctl(9,7,0x40);
    for(unsigned i=0;i<60;i++){
        tx(0,1,i,false);uint32_t tv[3]={1,0,i|((uint32_t)pattern(i)<<16)};view(4,tv);txbytes++;
    }
    tx(1,1,0,false);tx(2,1,0,true);EQ(ctl(8,7,0),2);EQ(ctl(12,8,0),1);ctl(9,7,2);
    // A real held ordinary result remains occupied across admin STOP and
    // service replacement. Only exact explicit ACK permits final drain.
    v=packet_hold(7,UINT64_C(0xabcdf0),0,0xbeef,0,false);
    EQ(v.response.accepted,false);EQ(ctl(12,9,0),0);
    ctl(6,0,0);runner_generation++;admin(1,0,0,false);ctl(7,100,0);
    admin(0,0,0,false);EQ(av.response.status&0x0cu,0); // not stopped/drained
    EQ(atlas_ne_packet_capture(&pb,&v),ATLAS_NE_OK);EQ(v.state,2);
    EQ(atlas_ne_packet_ack(&pb,&v),ATLAS_NE_OK);ctl(7,100,0);
    admin(0,0,0,false);EQ(av.response.status&0x0cu,0x0c);
    EQ(ctl(12,9,0),1);EQ(ctl(12,10,0),0);
    // After an actual device loss, a formerly retained packet is LOST,
    // not treated as ACKed. Same trusted session cannot recover it.
    admin(6,0,0,false);ctl(7,100,0);
    v=packet_hold(7,UINT64_C(0xabcdf1),0,0xface,0,false);EQ(v.response.accepted,false);
    ctl(13,0,0);runner_generation++;EQ(atlas_ne_packet_capture(&pb,&v),ATLAS_NE_OK);EQ(v.state,4);
    EQ(atlas_ne_packet_ack(&pb,&v),ATLAS_NE_INVALID);
    EQ(atlas_ne_packet_recover_local(&pb),ATLAS_NE_REFUSED);
    uint64_t prior_epoch=epoch;admin(0,0,2,false);EQ(epoch,prior_epoch+1);
    ctl(4,0,0);session+=UINT64_C(0x100000000);admin(5,session,0,false);
    admin(0,0,0,false);EQ(av.response.session,session);
    ctl(5,(uint32_t)(session>>32),(uint32_t)session);
    EQ(atlas_ne_packet_recover_local(&pb),ATLAS_NE_OK);
    EQ(atlas_ne_packet_capture(&pb,&v),ATLAS_NE_OK);EQ(v.state,0);
    admin(6,0,0,false);ctl(7,100,0);
    v=packet(7,UINT64_C(0xabcdf2),0,0,0,false);EQ(v.response.accepted,false);
    EQ(ctl(12,0,0),ctl(12,1,0)+1);EQ(ctl(12,2,0),commands);EQ(ctl(12,3,0),commands);
    EQ(ctl(12,4,0),ctl(12,5,0));EQ(ctl(12,6,0),ctl(12,7,0));
    fprintf(stderr,"PASS actual three-clock NIC C host: %u checks, %u reads %u writes, %u admin, %u RX/FCS frames, %u snapshot TX bytes\n",checks,reads,writes,commands,frames,txbytes);
    fprintf(stderr,"PASS production bounded runner %u steps, %u uncertain submit and %u uncertain ACK reconciled under continuous lease\n",runner_steps,runner_submit_uncertain,runner_ack_uncertain);
    return 0;
}
