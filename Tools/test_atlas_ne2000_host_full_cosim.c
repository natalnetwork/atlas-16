// Production host driver across both actual NIC adapters, three clocks,
// RX/TX and guest ports; no live I/O, fixture-only authority/proof.
#include "atlas_ne2000_host_driver.h"
#include "atlas_ne2000_packet_runner.h"
#include "atlas_ne2000_lane_service.h"
#include "atlas_ne2000_frame_service.h"
#include "atlas_ne2000_offline_loop.h"
#include "atlas_ne2000_bus_guard.h"
#ifdef ATLAS_OBSERVED_INGRESS
#include "atlas_ne2000_authority_observer.h"
#include "atlas_ne2000_authority_monitor.h"
#endif
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define EQ(a,b) do { assert((a)==(b)); checks++; } while(0)
static unsigned checks, reads, writes, frames, txbytes, commands;
static bool lose;
static unsigned runner_steps,runner_submit_uncertain,runner_ack_uncertain;
static unsigned tx_frame_steps,tx_frames_production;
static atlas_ne_frame_service frame_service;
static unsigned rx_frame_steps,rx_frames_production;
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
static atlas_ne_admin_view av;
#ifdef ATLAS_OBSERVED_INGRESS
static atlas_ne_rx_result rx_frame(uint8_t*,uint16_t,bool);
static atlas_ne_tx_result tx_frame(bool,bool,uint64_t,uint16_t);
static uint8_t payload(unsigned);
static uint32_t crc32(unsigned);
#endif
#ifdef ATLAS_TAGGED_INGRESS
/* Test fixture provider: real RTL checks caller-supplied tags on every
 * ordinary transfer, while this callback observes privileged fixture
 * authority coherently. It is not a physical HPS provider. */
static unsigned provider_transfers,provider_observations;
static bool revoke_after_submit;
#ifdef ATLAS_OBSERVED_INGRESS
static atlas_ne_authority_observer observer={0};
static atlas_ne_authority_monitor monitor={0};
static bool monitor_mode;
static unsigned observer_words;
static bool revoke_during_view;
static atlas_ne_bus_result observer_exchange(void*unused,bool wr,uint8_t off,uint32_t data,uint32_t*out){
    (void)unused;observer_words++;
    atlas_ne_bus_result result=exchange(wr?20:19,off,data,out);
    if(revoke_during_view&&!wr&&off==3){EQ(result,ATLAS_NE_BUS_OK);revoke_during_view=false;ctl(6,0,0);}
    return result;
}
#endif
static bool provider_observe(void*unused,atlas_ne_lease_observation*out){
    (void)unused;provider_observations++;
#ifdef ATLAS_OBSERVED_INGRESS
    return monitor_mode?atlas_ne_authority_monitor_observe(&monitor,out):atlas_ne_authority_observer_read(&observer,out);
#else
    out->authorized=!!ctl(16,0,0);
    uint32_t w[6];for(unsigned i=0;i<6;i++)w[i]=ctl(17,i,0);
    out->id=(atlas_ne_lease_id){(uint64_t)w[1]<<32|w[0],(uint64_t)w[3]<<32|w[2],(uint64_t)w[5]<<32|w[4]};return true;
#endif
}
static atlas_ne_bus_result provider_transfer(void*unused,const atlas_ne_lease_id*expected,bool wr,uint8_t off,uint32_t data,uint32_t*out){
    (void)unused;uint64_t ids[3]={expected->lifetime,expected->lease,expected->session};
    for(unsigned i=0;i<3;i++){ctl(18,i*2,(uint32_t)ids[i]);ctl(18,i*2+1,(uint32_t)(ids[i]>>32));}
    provider_transfers++;atlas_ne_bus_result r=exchange(wr,off,data,out);
    if(revoke_after_submit&&wr&&off==0&&data==2){EQ(r,ATLAS_NE_BUS_OK);revoke_after_submit=false;ctl(6,0,0);}
    return r;
}
static void prove_guarded_provider(bool guarded_frame,bool slow_fixture,bool fast_fixture,bool tight_fixture){
    (void)guarded_frame;(void)slow_fixture;(void)fast_fixture;(void)tight_fixture;
#ifdef ATLAS_OBSERVED_INGRESS
    atlas_ne_bus observer_bus={.exchange=observer_exchange};
    EQ(atlas_ne_authority_observer_init(&observer,&observer_bus),true);
#endif
    atlas_ne_bus_provider provider={.observe=provider_observe,.transfer=provider_transfer};
    atlas_ne_lease_observation obs;EQ(provider_observe(NULL,&obs),true);EQ(obs.authorized,true);EQ(obs.id.session,session);
#ifdef ATLAS_MANAGED_INGRESS
    EQ(obs.id.lease,1);
#endif
    atlas_ne_bus_guard guard={0};EQ(atlas_ne_bus_guard_bind(&guard,&provider,obs.id),true);atlas_ne_bus b=atlas_ne_bus_guard_view(&guard);
    EQ(atlas_ne_probe(&b,false),ATLAS_NE_OK);
    atlas_ne_packet_runner r={0};atlas_ne_packet_request q={.session=session,.token=UINT64_C(0x17345678),.lane=7,.op=0,.index=0x9abc,.data=0xcafe};
    EQ(atlas_ne_runner_begin(&r,obs.id.lease,session,&q,100),true);
    for(unsigned n=0;;n++){atlas_ne_run_state st=atlas_ne_runner_step(&r,&b,obs.id.lease,session);if(st==ATLAS_NE_RUN_DONE)break;EQ(st==ATLAS_NE_RUN_WAIT||st==ATLAS_NE_RUN_ACK,true);assert(n<100);}
    atlas_ne_packet_response rsp;EQ(atlas_ne_runner_result(&r,&rsp),true);EQ(rsp.accepted,false);
    q.token++;revoke_after_submit=true;
    EQ(atlas_ne_packet_submit(&b,&q),ATLAS_NE_UNCERTAIN);EQ(revoke_after_submit,false);EQ(guard.active,false);EQ(guard.reason,ATLAS_NE_GUARD_AUTHORITY);
    unsigned prior=provider_transfers;atlas_ne_packet_view view={0};
    EQ(atlas_ne_packet_capture(&b,&view),ATLAS_NE_REFUSED);EQ(provider_transfers,prior);
    // New independently observed lease permits only explicit exact retained
    // reconciliation, not resubmission or fabricated acknowledgment.
    atlas_ne_lease_observation next;EQ(provider_observe(NULL,&next),true);EQ(next.authorized,true);EQ(next.id.lifetime,obs.id.lifetime);EQ(next.id.session,session);EQ(next.id.lease>obs.id.lease,true);
#ifdef ATLAS_MANAGED_INGRESS
    EQ(next.id.lease,obs.id.lease+1);
#endif
    atlas_ne_bus_guard replacement={0};EQ(atlas_ne_bus_guard_bind(&replacement,&provider,next.id),true);atlas_ne_bus nb=atlas_ne_bus_guard_view(&replacement);
    for(unsigned n=0;;n++){EQ(atlas_ne_packet_capture(&nb,&view),ATLAS_NE_OK);EQ(view.has_request,true);EQ(view.request.token,q.token);EQ(view.request.session,q.session);EQ(view.request.data,q.data);if(view.state==2)break;EQ(view.state,1);assert(n<100);}
    EQ(view.response_valid,true);EQ(view.response.accepted,false);EQ(atlas_ne_packet_ack(&nb,&view),ATLAS_NE_OK);EQ(atlas_ne_probe(&nb,false),ATLAS_NE_OK);
    EQ(ctl(12,0,0),2);EQ(ctl(12,1,0),2);EQ(ctl(12,9,0),1);
#ifdef ATLAS_OBSERVED_INGRESS
    // Actual observer hardware, not torn fixture words. Revoke a
    // source lease between two successful observation word reads.
    revoke_during_view=true;atlas_ne_lease_observation torn=next;
    EQ(provider_observe(NULL,&torn),false);EQ(revoke_during_view,false);
    EQ(torn.authorized,false);EQ(torn.id.lifetime,0);EQ(torn.id.lease,0);EQ(torn.id.session,0);
    EQ(observer.active,true);
    atlas_ne_lease_observation fresh;EQ(provider_observe(NULL,&fresh),true);
    EQ(fresh.authorized,true);EQ(fresh.id.lifetime,next.id.lifetime);
    EQ(fresh.id.session,next.id.session);EQ(fresh.id.lease,next.id.lease+1);
    prior=provider_transfers;EQ(atlas_ne_packet_capture(&nb,&view),ATLAS_NE_REFUSED);EQ(provider_transfers,prior);
    EQ(ctl(12,0,0),2);EQ(ctl(12,1,0),2);
    fprintf(stderr,"PASS real coherent observer %u relative words; torn view invalidated, fresh lease3 observed\n",observer_words);
    if(guarded_frame){
        // Entire real accepted RX frame over the actual C guard and real
        // protected observer snapshot, then independent guest SRAM oracle.
        atlas_ne_bus_guard fresh_guard={0};
        unsigned frame_observer_start=observer_words;
        if(fast_fixture){
            EQ(atlas_ne_authority_monitor_bind(&monitor,&observer_bus),true);
            monitor_mode=true;
        }
        EQ(atlas_ne_bus_guard_bind(&fresh_guard,&provider,fresh.id),true);
        pb=atlas_ne_bus_guard_view(&fresh_guard);runner_generation=fresh.id.lease;
        EQ(atlas_ne_frame_init(&frame_service,runner_generation,session),true);
        uint8_t input[60];for(unsigned i=0;i<60;i++)input[i]=payload(i);
        atlas_ne_rx_result rx=rx_frame(input,60,true);fprintf(stderr,"guarded RX terminal code=%u reason=%u commit=%u steps=%u transfers=%u obswords=%u\n",rx.code,rx.reason,rx.commit_accepted,rx_frame_steps,provider_transfers,observer_words);
        EQ(rx.sequence,1);EQ(rx.disposition,ATLAS_NE_RX_TERMINAL);EQ(rx.reason,0);
        const uint32_t max_wait=ctl(21,0,0),accepted_bytes=ctl(22,0,0);
        if((!slow_fixture&&!fast_fixture)||tight_fixture){
            // Deliberately retain original 16K source-idle deadline:
            // a per-word protected observation may exceed it. This is
            // real terminal TIMEOUT, not fabricated successful RX.
            EQ(rx.code,10);EQ(rx.commit_accepted,false);EQ(ctl(12,8,0),0);
            EQ(ctl(8,7,0),0);ctl(9,0,0x62);EQ(ctl(8,7,0),0x46);ctl(9,0,0x22);
            EQ(max_wait,tight_fixture?4096:16384);EQ(accepted_bytes<60,true);
            fprintf(stderr,"PASS guarded RX correctly timed out: %u source clocks, %u/60 actual bytes, no commit/IRQ; observer words %u\n",max_wait,accepted_bytes,observer_words);
        }else{
            // Relax ONLY this diagnostic fixture, not default RTL.
            EQ(rx.code,7);EQ(rx.commit_accepted,true);EQ(ctl(12,8,0),1);
            EQ(ctl(8,7,0),1);ctl(9,7,1);ctl(10,0x4600,68);
            uint8_t bytes[68];for(unsigned i=0;i<34;i++){
                uint32_t word=ctl(8,32|16,0);bytes[2*i]=(uint8_t)word;bytes[2*i+1]=(uint8_t)(word>>8);
            }
            EQ(bytes[0],1);EQ(bytes[1],0x47);EQ(bytes[2],64);EQ(bytes[3],0);
            for(unsigned i=0;i<60;i++)EQ(bytes[4+i],payload(i));
            uint32_t crc=crc32(60);for(unsigned i=0;i<4;i++)EQ(bytes[64+i],(crc>>(8*i))&255);
            EQ(accepted_bytes,60);
            if(fast_fixture){EQ(max_wait<16384,true);}
            else{EQ(max_wait>16384,true);EQ(max_wait<262144,true);}
            fprintf(stderr,"PASS guarded real RX frame (%s): %u frame steps, %u observer words in frame, max source idle %u clocks, exact guest SRAM/FCS and IRQ\n",
                  fast_fixture?"retained monitor original deadline":"diagnostic relaxed deadline",rx_frame_steps,observer_words-frame_observer_start,max_wait);
        }
        EQ(fresh_guard.active,true);EQ(observer.active,true);
        EQ(ctl(12,0,0),ctl(12,1,0));EQ(ctl(12,9,0),1);
        if(fast_fixture&&!tight_fixture){
            // Same monitor/lease across an actual TX snapshot and exact
            // definitive local result. This never sends to a wire.
            unsigned tx_observer_start=observer_words;
            ctl(9,7,0x7f);ctl(9,0,0x26);ctl(7,300,0);
            atlas_ne_tx_result tx=tx_frame(true,true,1,60);
            EQ(tx.disposition,ATLAS_NE_TX_LOCAL_SUCCESS);EQ(tx.descriptor.ticket,1);
            EQ(ctl(8,7,0),2);EQ(ctl(8,4,0),1);EQ(ctl(12,8,0),1);ctl(9,7,2);
            EQ(ctl(12,0,0),ctl(12,1,0));EQ(ctl(12,9,0),1);
            fprintf(stderr,"PASS guarded real TX frame retained monitor: %u frame steps, %u observer words, immutable 60-byte snapshot and local PTX\n",tx_frame_steps,observer_words-tx_observer_start);
            // Exact status loss after real frame: no further packet words,
            // explicit release of known invalid snapshot, independently
            // observed lease4; old guard is permanently closed.
            ctl(6,0,0);prior=provider_transfers;
            EQ(atlas_ne_packet_capture(&pb,&view),ATLAS_NE_REFUSED);
            EQ(provider_transfers,prior);EQ(monitor.active,false);
            EQ(atlas_ne_authority_monitor_release(&monitor),true);
            monitor_mode=false;atlas_ne_lease_observation final;
            EQ(provider_observe(NULL,&final),true);EQ(final.authorized,true);EQ(final.id.lease,fresh.id.lease+1);
            EQ(final.id.session,fresh.id.session);EQ(final.id.lifetime,fresh.id.lifetime);
            EQ(atlas_ne_packet_capture(&pb,&view),ATLAS_NE_REFUSED);EQ(provider_transfers,prior);
            fprintf(stderr,"PASS retained monitor explicit invalid release and fresh lease4; no stale transfer\n");
        }
        if(tight_fixture){EQ(atlas_ne_authority_monitor_release(&monitor),true);monitor_mode=false;}
        atlas_ne_bus_guard_close(&fresh_guard);
    }
#endif
    fprintf(stderr,"PASS actual tagged NIC C lease provider %u checks, %u transfers, %u observations, exact retired replacement; no replay\n",checks,provider_transfers,provider_observations);
}
#endif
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
static atlas_ne_rx_result rx_frame(uint8_t*data,uint16_t length,bool overwrite){
    EQ(atlas_ne_frame_queue_rx(&frame_service,data,length,150000),true);
    if(overwrite)memset(data,0,length);
    for(unsigned n=0;;n++){
        atlas_ne_frame_state st=atlas_ne_frame_step(&frame_service,&pb,runner_generation,session);rx_frame_steps++;
        if(st==ATLAS_NE_FRAME_RX_DONE)break;
        EQ(st>=ATLAS_NE_FRAME_RX_BEGIN&&st<=ATLAS_NE_FRAME_RX_ACK,true);assert(n<150000);
    }
    atlas_ne_rx_result r;EQ(atlas_ne_frame_get_rx(&frame_service,&r),true);rx_frames_production++;return r;
}
static uint8_t pattern(unsigned i){return (uint8_t)((i*73)^(i>>4)^0xa7);}
static atlas_ne_tx_result tx_frame(bool mutate,bool success,uint64_t ticket,uint16_t length){
    EQ(atlas_ne_frame_start_tx(&frame_service,150000),true);bool changed=false;
    for(unsigned n=0;;n++){
        atlas_ne_frame_state st=atlas_ne_frame_step(&frame_service,&pb,runner_generation,session);tx_frame_steps++;
        if(st==ATLAS_NE_FRAME_TX_HANDOFF)break;
        EQ(st>=ATLAS_NE_FRAME_TX_DESCRIPTOR&&st<=ATLAS_NE_FRAME_TX_RELEASE,true);assert(n<150000);
        if(mutate&&!changed&&st==ATLAS_NE_FRAME_TX_READ&&frame_service.index==0){
            // Actual guest rewrites its source after descriptor acquisition.
            ctl(11,0x4000,length);for(unsigned i=0;i<length/2;i++)ctl(9,32|16,0x5aa5);ctl(9,7,0x40);changed=true;
        }
    }
    EQ(changed,mutate);atlas_ne_tx_descriptor desc;static uint8_t bytes[1514];
    EQ(atlas_ne_frame_copy_tx(&frame_service,runner_generation,session,bytes,sizeof(bytes),&desc),true);
    EQ(desc.ticket,ticket);EQ(desc.length,length);
    for(unsigned i=0;i<length;i++){EQ(bytes[i],mutate?pattern(i):((i&1)?0x5a:0xa5));txbytes++;}
    // No guest completion from release or copy; offline fixture records
    // a definitive decision, NOT external Ethernet transmission.
    EQ(ctl(8,7,0),0);EQ(ctl(12,8,0),0);
    EQ(atlas_ne_frame_record_tx(&frame_service,runner_generation,session,ticket,success?ATLAS_NE_TX_DEFINITE_SUCCESS:ATLAS_NE_TX_DEFINITE_FAILURE),true);
    for(unsigned n=0;;n++){
        atlas_ne_frame_state st=atlas_ne_frame_step(&frame_service,&pb,runner_generation,session);tx_frame_steps++;
        if(st==ATLAS_NE_FRAME_TX_DONE)break;
        EQ(st,ATLAS_NE_FRAME_TX_COMPLETE);assert(n<150000);
    }
    atlas_ne_tx_result result;EQ(atlas_ne_frame_get_tx(&frame_service,&result),true);tx_frames_production++;return result;
}
static uint8_t payload(unsigned i){
    static const uint8_t dest[6]={2,0x41,0x54,0x16,0,1};
    return i<6?dest[i]:(uint8_t)((i-6)*17+23);
}
static uint32_t crc32(unsigned length){
    uint32_t c=UINT32_MAX;
    for(unsigned i=0;i<length;i++){c^=payload(i);for(unsigned j=0;j<8;j++)c=(c>>1)^((c&1)?0xedb88320u:0);}
    return ~c;
}
int main(int argc,char**argv){
    bool stress=argc==2&&!strcmp(argv[1],"--stress");
#ifdef ATLAS_TAGGED_INGRESS
    bool guarded_frame=false,slow_fixture=false,fast_fixture=false,tight_fixture=false;
#ifdef ATLAS_OBSERVED_INGRESS
    slow_fixture=argc==2&&!strcmp(argv[1],"--guarded-frame-slow");
    tight_fixture=argc==2&&!strcmp(argv[1],"--guarded-frame-fast-tight");
    fast_fixture=tight_fixture||(argc==2&&!strcmp(argv[1],"--guarded-frame-fast"));
    guarded_frame=slow_fixture||fast_fixture||(argc==2&&!strcmp(argv[1],"--guarded-frame-timeout"));
#endif
    bool lease_provider=argc==2&&!strcmp(argv[1],"--lease-provider");assert(argc==1||stress||lease_provider||guarded_frame);
#else
    assert(argc==1||stress);
#endif
    EQ(atlas_ne_probe(&ab,true),ATLAS_NE_OK);
    admin(0,0,2,true);EQ(epoch,2);
    ctl(4,0,0);admin(5,session,0,false);admin(0,0,0,false);EQ(av.response.session,session);
    ctl(5,(uint32_t)(session>>32),(uint32_t)session);
    admin(6,0,0,false);ctl(7,100,0);EQ(atlas_ne_probe(&pb,false),ATLAS_NE_OK);
#ifdef ATLAS_TAGGED_INGRESS
    EQ(ctl(14,0,0),1);EQ(ctl(15,0,0),1);
    if(lease_provider||guarded_frame){prove_guarded_provider(guarded_frame,slow_fixture,fast_fixture,tight_fixture);return 0;}
#endif
    // Actual malformed lane reply, with lost submit acknowledgment.
    atlas_ne_packet_view v=packet(7,UINT64_C(0xabcdef),0,0xcafe,0,true);
    EQ(v.response.accepted,false);EQ(v.response.result,0);
    v=packet_ex(7,UINT64_C(0xabcdee),0,0xcafd,0,false,true);
    EQ(v.response.accepted,false);EQ(v.response.result,0);
    EQ(runner_submit_uncertain,1);EQ(runner_ack_uncertain,1);
    EQ(atlas_ne_frame_init(&frame_service,runner_generation,session),true);
    uint8_t input[60];for(unsigned i=0;i<60;i++)input[i]=payload(i);
    atlas_ne_rx_result rxr=rx_frame(input,60,true);
    EQ(rxr.sequence,1);EQ(rxr.disposition,ATLAS_NE_RX_TERMINAL);EQ(rxr.code,7);EQ(rxr.reason,0);EQ(rxr.commit_accepted,true);
    EQ(ctl(12,8,0),1);frames++;fprintf(stderr,"production RX 60 bytes accepted\n");
    EQ(ctl(8,7,0),1);ctl(9,7,1);
    // Read header + frame + exact CRC through actual guest remote DMA.
    ctl(10,0x4600,68);uint8_t bytes[68];for(unsigned i=0;i<34;i++){
        uint32_t word=ctl(8,32|16,0);bytes[2*i]=(uint8_t)word;bytes[2*i+1]=(uint8_t)(word>>8);
    }
    EQ(bytes[0],1);EQ(bytes[1],0x47);EQ(bytes[2],64);EQ(bytes[3],0);
    for(unsigned i=0;i<60;i++)EQ(bytes[4+i],payload(i));
    uint32_t crc=crc32(60);for(unsigned i=0;i<4;i++)EQ(bytes[64+i],(crc>>(8*i))&255);
    // Max-length filtered frame exercises all RX words but not a second
    // guest receive commit. Clear prior DMA interrupt before observation.
    ctl(9,7,0x7f);static uint8_t filtered[1514];for(unsigned i=0;i<sizeof(filtered);i++)filtered[i]=pattern(i);
    filtered[0]=4; // other unicast destination, filter rejects
    rxr=rx_frame(filtered,sizeof(filtered),false);
    EQ(rxr.sequence,2);EQ(rxr.disposition,ATLAS_NE_RX_TERMINAL);EQ(rxr.code,1);EQ(rxr.reason,0);EQ(rxr.commit_accepted,true);
    EQ(ctl(8,7,0),0);EQ(ctl(12,8,0),0);
    fprintf(stderr,"production RX accepted and max filtered passed\n");
    if(stress){
        // Ring starts at 0x47 after initial accepted packet. Six 256-byte
        // pages for maximum Ethernet frame + RX header + FCS end at 0x4d.
        static uint8_t maximum[1514];for(unsigned i=0;i<sizeof(maximum);i++)maximum[i]=payload(i);
        rxr=rx_frame(maximum,sizeof(maximum),true);EQ(rxr.sequence,3);EQ(rxr.disposition,ATLAS_NE_RX_TERMINAL);
        EQ(rxr.code,7);EQ(rxr.reason,0);EQ(rxr.commit_accepted,true);EQ(ctl(8,7,0),1);frames++;
        ctl(9,7,1);ctl(10,0x4700,1522);static uint8_t actual[1522];
        for(unsigned i=0;i<761;i++){uint32_t w=ctl(8,32|16,0);actual[2*i]=(uint8_t)w;actual[2*i+1]=(uint8_t)(w>>8);}
        EQ(actual[0],1);EQ(actual[1],0x4d);EQ(actual[2],0xee);EQ(actual[3],5);
        for(unsigned i=0;i<1514;i++)EQ(actual[4+i],payload(i));
        uint32_t maxcrc=crc32(1514);for(unsigned i=0;i<4;i++)EQ(actual[1518+i],(maxcrc>>(8*i))&255);
        ctl(9,7,0x7f);fprintf(stderr,"production RX maximum accepted, exact ring/FCS passed\n");
    }
    // Guest starts TX; production frame service collects and exposes an
    // immutable snapshot. The test makes an offline definitive decision.
    ctl(9,0,0x26);ctl(7,300,0);atlas_ne_tx_result tr=tx_frame(true,true,1,60);
    EQ(tr.disposition,ATLAS_NE_TX_LOCAL_SUCCESS);EQ(tr.descriptor.ticket,1);EQ(ctl(8,7,0),2);EQ(ctl(8,4,0),1);EQ(ctl(12,8,0),1);ctl(9,7,2);
    // Second snapshot reflects updated guest bytes; definite offline failure
    // must result in actual TXE, never PTX.
    ctl(9,0,0x26);ctl(7,300,0);tr=tx_frame(false,false,2,60);
    EQ(tr.disposition,ATLAS_NE_TX_LOCAL_FAILURE);EQ(tr.descriptor.ticket,2);EQ(ctl(8,7,0),8);EQ(ctl(8,4,0),8);EQ(ctl(12,8,0),1);ctl(9,7,8);
    if(stress){
        ctl(9,4,0x40);ctl(9,5,1514&255);ctl(9,6,1514>>8);
        ctl(11,0x4000,1514);for(unsigned i=0;i<757;i++)ctl(9,32|16,pattern(i*2)|((unsigned)pattern(i*2+1)<<8));ctl(9,7,0x7f);
        ctl(9,0,0x26);ctl(7,12000,0);tr=tx_frame(true,true,3,1514);
        EQ(tr.disposition,ATLAS_NE_TX_LOCAL_SUCCESS);EQ(tr.descriptor.ticket,3);EQ(ctl(8,7,0),2);EQ(ctl(8,4,0),1);EQ(ctl(12,8,0),1);ctl(9,7,2);
        fprintf(stderr,"production TX maximum immutable snapshot passed\n");
    }
    EQ(atlas_ne_frame_start_tx(&frame_service,1000),true);
    for(unsigned n=0;;n++){atlas_ne_frame_state st=atlas_ne_frame_step(&frame_service,&pb,runner_generation,session);tx_frame_steps++;if(st==ATLAS_NE_FRAME_TX_DONE)break;EQ(st,ATLAS_NE_FRAME_TX_DESCRIPTOR);assert(n<1000);}
    EQ(atlas_ne_frame_get_tx(&frame_service,&tr),true);EQ(tr.disposition,ATLAS_NE_TX_NO_DESCRIPTOR);
    fprintf(stderr,"production TX success/failure/no descriptor passed\n");
    // Explicit offline diagnostic loopback: a real guest TX snapshot
    // enters a one-frame in-memory queue, then the same service receives
    // it into actual guest packet SRAM. This does not open a socket.
    atlas_ne_offline_loop loop={0};EQ(atlas_ne_loop_init(&loop,runner_generation,session),true);
    ctl(9,4,0x40);ctl(9,5,60);ctl(9,6,0);ctl(11,0x4000,60);
    for(unsigned i=0;i<30;i++)ctl(9,32|16,payload(i*2)|((unsigned)payload(i*2+1)<<8));
    ctl(9,7,0x7f);
    ctl(9,0,0x26);ctl(7,300,0);EQ(atlas_ne_loop_start_tx(&loop,&frame_service,runner_generation,session,150000),true);
    while(frame_service.state!=ATLAS_NE_FRAME_TX_HANDOFF){
        atlas_ne_frame_state st=atlas_ne_frame_step(&frame_service,&pb,runner_generation,session);
        EQ(st>=ATLAS_NE_FRAME_TX_DESCRIPTOR&&st<=ATLAS_NE_FRAME_TX_HANDOFF,true);tx_frame_steps++;
    }
    EQ(atlas_ne_loop_from_tx(&loop,&frame_service,runner_generation,session),ATLAS_NE_LOOP_QUEUED);
    EQ(loop.ticket,stress?4:3);EQ(loop.length,60);for(unsigned i=0;i<60;i++)EQ(loop.bytes[i],payload(i));
    EQ(atlas_ne_loop_from_tx(&loop,&frame_service,runner_generation,session),ATLAS_NE_LOOP_BUSY);
    EQ(atlas_ne_loop_to_rx(&loop,&frame_service,runner_generation,session,100000),ATLAS_NE_LOOP_BUSY);
    while(frame_service.state!=ATLAS_NE_FRAME_TX_DONE){atlas_ne_frame_state st=atlas_ne_frame_step(&frame_service,&pb,runner_generation,session);EQ(st==ATLAS_NE_FRAME_TX_COMPLETE||st==ATLAS_NE_FRAME_TX_DONE,true);tx_frame_steps++;}
    EQ(atlas_ne_frame_get_tx(&frame_service,&tr),true);EQ(tr.disposition,ATLAS_NE_TX_LOCAL_SUCCESS);EQ(ctl(8,7,0),2);ctl(9,7,2);txbytes+=60;tx_frames_production++;
    // Previously read RX packets are released by ordinary guest BNRY.
    const unsigned ring_page=stress?0x4d:0x47;ctl(9,3,ring_page-1);
    EQ(atlas_ne_loop_to_rx(&loop,&frame_service,runner_generation,session,150000),ATLAS_NE_LOOP_TRANSFERRED);
    EQ(atlas_ne_loop_to_rx(&loop,&frame_service,runner_generation,session,150000),ATLAS_NE_LOOP_EMPTY);
    while(frame_service.state!=ATLAS_NE_FRAME_RX_DONE){atlas_ne_frame_state st=atlas_ne_frame_step(&frame_service,&pb,runner_generation,session);EQ(st>=ATLAS_NE_FRAME_RX_BEGIN&&st<=ATLAS_NE_FRAME_RX_DONE,true);rx_frame_steps++;}
    EQ(atlas_ne_frame_get_rx(&frame_service,&rxr),true);EQ(rxr.disposition,ATLAS_NE_RX_TERMINAL);EQ(rxr.sequence,stress?4:3);EQ(rxr.code,7);EQ(rxr.commit_accepted,true);EQ(ctl(8,7,0),1);EQ(ctl(12,8,0),1);frames++;rx_frames_production++;
    ctl(9,7,1);ctl(10,ring_page<<8,68);for(unsigned i=0;i<34;i++){uint32_t w=ctl(8,32|16,0);bytes[2*i]=(uint8_t)w;bytes[2*i+1]=(uint8_t)(w>>8);}
    EQ(bytes[0],1);EQ(bytes[1],ring_page+1);EQ(bytes[2],64);EQ(bytes[3],0);for(unsigned i=0;i<60;i++)EQ(bytes[4+i],payload(i));
    for(unsigned i=0;i<4;i++)EQ(bytes[64+i],(crc>>(8*i))&255);
    ctl(9,7,0x7f);
    fprintf(stderr,"production offline TX-to-RX loopback exact guest SRAM and CRC passed\n");
    // A real held ordinary result remains occupied across admin STOP and
    // service replacement. Only exact explicit ACK permits final drain.
    v=packet_hold(7,UINT64_C(0xabcdf0),0,0xbeef,0,false);
    EQ(v.response.accepted,false);EQ(ctl(12,9,0),0);
    ctl(6,0,0);runner_generation++;
#ifdef ATLAS_TAGGED_INGRESS
    EQ(ctl(14,0,0),1);EQ(ctl(15,0,0),1);
#endif
    admin(1,0,0,false);ctl(7,100,0);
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
    fprintf(stderr,"PASS production RX frame service %u steps, %u frames incl maximum filtered\n",rx_frame_steps,rx_frames_production);
    fprintf(stderr,"PASS production TX frame handoff %u steps, %u definitive decisions\n",tx_frame_steps,tx_frames_production);
    return 0;
}
