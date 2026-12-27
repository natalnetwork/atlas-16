/* Native full AtlasOS + ordered host service through actual RTL. Every
 * RAM/framebuffer observation is a read-only simulation probe, not MMIO. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "../Software/tools/atlas_ddr_exchange.h"
static unsigned checks,reads,writes,sectors;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL native exchange line %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static uint32_t tx(unsigned op,unsigned index,uint32_t value){
    printf("%x %x %x\n",op,index,value);fflush(stdout);
    uint32_t r;CHECK(scanf("%x",&r)==1);return r;
}
static uint16_t ram(unsigned index){return (uint16_t)tx(3,index,0);}
static uint16_t screen(unsigned index){return (uint16_t)tx(4,index,0);}
static void tick(unsigned n){(void)tx(5,0,n);}
static int br(void *ctx,unsigned a,uint32_t *v){(void)ctx;++reads;*v=tx(0,a,0);return 0;}
static int bw(void *ctx,unsigned a,uint32_t v){(void)ctx;++writes;(void)tx(1,a,v);return 0;}
static void pump(atlas_ddr_exchange *e,unsigned cycles){
    tick(cycles);
    atlas_service_result r=atlas_ddr_exchange_poll(e);
    CHECK(r==ATLAS_SERVICE_IDLE||r==ATLAS_SERVICE_COMPLETE);
    if(r==ATLAS_SERVICE_COMPLETE)++sectors;
}
static void key(atlas_ddr_exchange *e,unsigned code){
    uint16_t before=ram(24);
    CHECK(atlas_ddr_exchange_key(e,code)==0);
    unsigned i=0;
    for(;i<50;++i){
        pump(e,500);
        if(ram(156)!=(uint16_t)before&&ram(146)==0&&ram(147)!=1)break;
    }
    CHECK(i<50);
    pump(e,1200);
    CHECK(atlas_ddr_exchange_key(e,0)==0);
    for(i=0;i<50&&ram(23)!=0;++i)pump(e,500);
    CHECK(i<50);
}
static void command(atlas_ddr_exchange *e,const char *s,unsigned count,unsigned outcome){
    for(const char *p=s;*p;++p)key(e,(unsigned char)*p);
    key(e,128);
    unsigned i=0;
    for(;i<3000;++i){
        pump(e,1000);
        if(ram(155)==1&&ram(187)==count&&ram(146)==0&&ram(147)!=1)break;
    }
    CHECK(i<3000);CHECK(ram(188)==outcome);CHECK(ram(157)==0&&ram(158)==0);
    fprintf(stderr,"native command %s: result %u, completed sectors %u\n",s,outcome,sectors);
}
static void text(unsigned row,unsigned col,const char *s,const uint16_t *font){
    for(unsigned i=0;s[i];i++)for(unsigned y=0;y<8;y++){
        unsigned off=(32+row*8+y)*32+col+i;
        CHECK(screen(off)==font[((unsigned char)s[i]-32)*8+y]);
    }
}
int main(int argc,char **argv){
    CHECK(argc==4||argc==5);
    const char *program_text=argc==5?argv[4]:"PC EXCHANGE DEMO";
    static uint16_t rom[32768],font[768];unsigned n=0,v;
    FILE *f=fopen(argv[1],"r");CHECK(f);
    while(fscanf(f,"%x",&v)==1){CHECK(n<32768&&v<=65535);rom[n++]=(uint16_t)v;}
    CHECK(feof(f)&&fclose(f)==0&&n>10000);
    f=fopen(argv[3],"r");CHECK(f);
    for(unsigned j=0;j<768;j++){CHECK(fscanf(f,"%x",&v)==1&&v<=65535);font[j]=(uint16_t)v;}
    CHECK(fclose(f)==0);
    atlas_sector_bus bus={.read=br,.write=bw};
    atlas_ddr_full_session g=ATLAS_DDR_FULL_SESSION_INIT;
    atlas_ddr_window_proof p={.byte_base=0x08000000,.size_bytes=0x08000000,.kernel_reserved=true,.no_map=true,.exclusive_owner=true,.bridge_ready=true,.firmware_clear=true,.verified_bitstream=true};
    CHECK(atlas_ddr_full_arm(&g,bus,p,50)==ATLAS_DDR_OK);
    CHECK(atlas_ddr_full_start(&g,50)==ATLAS_DDR_OK);
    CHECK(atlas_ddr_full_load(&g,rom,n,true)==ATLAS_LOAD_OK);
    fprintf(stderr,"loaded %u native AtlasOS instructions\n",n);
    atlas_ddr_exchange e=ATLAS_DDR_EXCHANGE_INIT;
    unsigned i=0;
    for(;i<1000&&ram(155)!=1;++i)tick(1000);
    CHECK(i<1000&&ram(16)==0x1601&&ram(20)==2);
    CHECK(atlas_ddr_exchange_arm(&e,&g,argv[2],0x7e1420u)==ATLAS_SERVICE_ARMED);
    text(0,0,"ATLAS> ",font);
    command(&e,"MOUNT",1,6);CHECK(ram(189)==1&&ram(245)==2);text(1,0,"MOUNT OK",font);
    command(&e,"TYPE LETTER.TXT",2,7);text(3,0,"WINDOWS AND LINUX SAY HELLO",font);
    command(&e,"RUN HELLO.ATX",3,19);CHECK(ram(9217)==1&&ram(9218)==42);
    text(6,0,program_text,font);text(8,0,"RUN OK 0x002A",font);
    CHECK(sectors==6);
    CHECK(atlas_ddr_full_revoke(&g,50)==ATLAS_DDR_OK&&!g.reservation_required);
    unsigned old=writes;
    CHECK(atlas_ddr_exchange_poll(&e)==ATLAS_SERVICE_LINK_ERROR&&atlas_ddr_exchange_key(&e,65)!=0&&writes==old);
    atlas_ddr_exchange_close(&e);
    fprintf(stderr,"PASS real native AtlasOS MOUNT TYPE RUN 42 and framebuffer glyphs through ordered C HPS exchange service: %u checks, %u reads %u writes %u sectors\n",checks,reads,writes,sectors);
    return 0;
}
