#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <linux/input-event-codes.h>
#include "../Software/tools/atlas_mouse_input.h"
#include "../Software/tools/atlas_ddr_full_host.h"
#include "../Software/tools/atlas_ddr_exchange.h"
static unsigned checks,reads,writes;
static bool fail_data_delivery;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL full DDR co-sim %d: %s\n",__LINE__,#x);exit(1);}}while(0)
static uint32_t tx(unsigned op,unsigned index,uint32_t value){printf("%x %x %x\n",op,index,value);fflush(stdout);uint32_t r;CHECK(scanf("%x",&r)==1);return r;}
static int br(void *ctx,unsigned a,uint32_t *v){(void)ctx;++reads;*v=tx(0,a,0);return 0;}
static int bw(void *ctx,unsigned a,uint32_t v){
 (void)ctx;++writes;(void)tx(1,a,v);
 if(a==ATLAS_HPS_DATA&&fail_data_delivery){fail_data_delivery=false;return -1;}
 return 0;
}
static int mouse_sink(void *ctx,uint16_t x,uint16_t y,uint16_t buttons){
 return atlas_ddr_exchange_mouse(ctx,x,y,buttons);
}
int main(int argc,char **argv){
 CHECK(argc==3||(argc==4&&!strcmp(argv[3],"--pointer")));
 bool pointer=argc==4;
 atlas_sector_bus bus={.read=br,.write=bw};atlas_ddr_full_session s=ATLAS_DDR_FULL_SESSION_INIT;
 atlas_ddr_window_proof p={.byte_base=0x08000000,.size_bytes=0x08000000,.kernel_reserved=true,.no_map=true,.exclusive_owner=true,.bridge_ready=true,.firmware_clear=true,.verified_bitstream=true};
 const uint16_t rom[]={42,0xec10,0x7000,0xe308,0x7000,0xfc10,123,0xe308,8,0xea87};
 CHECK(tx(2,0,0)==0&&tx(2,3,0)==0);
 CHECK(atlas_ddr_full_arm(&s,bus,p,50)==ATLAS_DDR_OK&&tx(2,2,0)==1&&tx(2,3,0)==0);
 CHECK(atlas_ddr_full_start(&s,50)==ATLAS_DDR_OK&&tx(2,3,0)==0&&tx(2,6,0)==1);
 CHECK(atlas_ddr_full_load(&s,rom,sizeof rom/sizeof *rom,true)==ATLAS_LOAD_OK);
 CHECK(tx(2,4,0)==42&&tx(2,5,0)==42&&tx(2,0,0)==1&&tx(2,3,0)>0);
 // Fresh guest load invalidates the first run; no media is attached yet.
 uint16_t exchange_rom[256];unsigned count=0,x;
 FILE *f=fopen(argv[1],"r");CHECK(f!=NULL);
 while(fscanf(f,"%x",&x)==1){CHECK(count<256&&x<=0xffff);exchange_rom[count++]=(uint16_t)x;}
 CHECK(feof(f)&&fclose(f)==0&&count>0);
 atlas_ddr_exchange e=ATLAS_DDR_EXCHANGE_INIT;
 atlas_disk_image image=ATLAS_DISK_IMAGE_INIT;uint8_t expected[512];
 CHECK(atlas_image_open(&image,argv[2],false)==ATLAS_IMAGE_OK);
 CHECK(atlas_image_read(&image,0,expected)==ATLAS_IMAGE_OK);
 atlas_image_close(&image);
 CHECK(atlas_ddr_full_load(&s,exchange_rom,count,true)==ATLAS_LOAD_OK);
 unsigned untouched=writes;
 CHECK(atlas_ddr_exchange_arm(&e,&s,".",0x7e1420u)==ATLAS_SERVICE_MEDIA_ERROR&&writes==untouched);
 CHECK(atlas_ddr_exchange_arm(&e,&s,argv[2],0)==ATLAS_SERVICE_PROTOCOL_ERROR&&writes==untouched);
 CHECK(atlas_ddr_exchange_arm(&e,&s,argv[2],0x7e1420u)==ATLAS_SERVICE_ARMED);
 atlas_ddr_exchange duplicate=ATLAS_DDR_EXCHANGE_INIT;
 CHECK(atlas_ddr_exchange_arm(&duplicate,&s,argv[2],0x7e1421u)==ATLAS_SERVICE_PROTOCOL_ERROR);
 atlas_service_result result=ATLAS_SERVICE_IDLE;
 for(unsigned i=0;i<100&&result==ATLAS_SERVICE_IDLE;i++)result=atlas_ddr_exchange_poll(&e);
 CHECK(result==ATLAS_SERVICE_COMPLETE);
 CHECK(tx(2,4,0)==((uint32_t)expected[0]|(uint32_t)expected[1]<<8));
 CHECK(tx(2,7,0)==((uint32_t)expected[2]|(uint32_t)expected[3]<<8));
 unsigned before_key=writes;
 CHECK(atlas_ddr_exchange_mouse(&e,854,1,0x8001)!=0&&writes==before_key);
 CHECK(atlas_ddr_exchange_mouse(&e,0,480,0x8001)!=0&&writes==before_key);
 CHECK(atlas_ddr_exchange_mouse(&e,1,2,0x8010)!=0&&writes==before_key);
 CHECK(atlas_ddr_exchange_mouse(&e,1,2,1)!=0&&writes==before_key);
 if(pointer){
     CHECK(atlas_ddr_exchange_mouse(&e,853,479,0x8005)==0);
     (void)tx(5,0,1000);
     CHECK(tx(3,128,0)==853&&tx(3,129,0)==479&&tx(3,130,0)==0x8005);
     unsigned meta=tx(3,127,0);CHECK((meta&0xc000u)==0xc000u);
     CHECK(atlas_ddr_exchange_mouse(&e,3,4,0)==0);
     (void)tx(5,0,1000);
     CHECK(tx(3,128,0)==3&&tx(3,129,0)==4&&tx(3,130,0)==0);
     CHECK(tx(3,127,0)!=meta&&(tx(3,127,0)&0xc000u)==0xc000u);
     atlas_mouse_input mouse=ATLAS_MOUSE_INPUT_INIT;
     CHECK(atlas_mouse_attach(&mouse,mouse_sink,&e,0)==0);
     unsigned report_before=writes;
     CHECK(atlas_mouse_event(&mouse,EV_REL,REL_X,-1000)==0);
     CHECK(atlas_mouse_event(&mouse,EV_REL,REL_Y,1000)==0);
     CHECK(atlas_mouse_event(&mouse,EV_KEY,BTN_LEFT,1)==0&&writes==report_before);
     CHECK(atlas_mouse_event(&mouse,EV_SYN,SYN_REPORT,0)==0&&writes==report_before+1);
     (void)tx(5,0,1000);
     CHECK(tx(3,128,0)==0&&tx(3,129,0)==479&&tx(3,130,0)==0x8001);
     CHECK(atlas_mouse_event(&mouse,EV_SYN,SYN_DROPPED,0)==0);
     (void)tx(5,0,1000);CHECK(tx(3,130,0)==0);
     CHECK(atlas_mouse_event(&mouse,EV_SYN,SYN_REPORT,0)==2);
     CHECK(atlas_mouse_resync(&mouse,1)==0);
     (void)tx(5,0,1000);CHECK(tx(3,130,0)==0x8001);
     CHECK(atlas_mouse_disconnect(&mouse)==0);
     (void)tx(5,0,1000);CHECK(tx(3,130,0)==0);
     fprintf(stderr,"PASS native atomic mouse, evdev frame and coherent guest sample\n");
 }else CHECK(atlas_ddr_exchange_mouse(&e,10,20,0x8001)!=0&&writes==before_key);
 before_key=writes;
 CHECK(atlas_ddr_exchange_key(&e,0xffff)!=0&&writes==before_key);
 CHECK(atlas_ddr_exchange_key(&e,139)!=0&&writes==before_key);
 CHECK(atlas_ddr_exchange_key(&e,141)!=0&&writes==before_key);
 // Desktop Escape is the explicit next bounded event; all other
 // new special codes remain rejected. Real guest captures 140.
 CHECK(atlas_ddr_exchange_key(&e,140)==0&&tx(2,8,0)==140);
 CHECK(atlas_ddr_exchange_key(&e,0)==0);
 result=ATLAS_SERVICE_IDLE;
 for(unsigned i=0;i<100&&result==ATLAS_SERVICE_IDLE;i++){
     (void)tx(5,0,500);result=atlas_ddr_exchange_poll(&e);
 }
 CHECK(result==ATLAS_SERVICE_MEDIA_ERROR&&e.service.media_status==ATLAS_IMAGE_READ_ONLY);
 (void)tx(5,0,1000);CHECK(tx(3,126,0)==((ATLAS_IMAGE_READ_ONLY<<8)|3));
 // Replacing a running ROM must invalidate the previous media and input
 // binding even when the new guest is itself valid and active.
 CHECK(atlas_ddr_full_load(&s,exchange_rom,count,true)==ATLAS_LOAD_OK);
 unsigned reloaded=writes;
 CHECK(atlas_ddr_exchange_poll(&e)==ATLAS_SERVICE_LINK_ERROR);
 CHECK(atlas_ddr_exchange_key(&e,'X')!=0&&writes==reloaded);
 CHECK(atlas_ddr_exchange_mouse(&e,0,0,0)!=0&&writes==reloaded);
 // Uncertain delivery after a real data-register write must be terminal,
 // not auto-replayed. Attach a fresh media token after the fresh ROM.
 atlas_ddr_exchange e2=ATLAS_DDR_EXCHANGE_INIT;
 CHECK(atlas_ddr_exchange_arm(&e2,&s,argv[2],0x7e1421u)==ATLAS_SERVICE_ARMED);
 result=ATLAS_SERVICE_IDLE;fail_data_delivery=true;
 for(unsigned i=0;i<100&&result==ATLAS_SERVICE_IDLE;i++){
     (void)tx(5,0,500);result=atlas_ddr_exchange_poll(&e2);
 }
 CHECK(result==ATLAS_SERVICE_LINK_ERROR&&!fail_data_delivery&&e2.closed);
 unsigned faulted=writes;
 CHECK(atlas_ddr_exchange_poll(&e2)==ATLAS_SERVICE_LINK_ERROR);
 CHECK(atlas_ddr_exchange_key(&e2,65)!=0&&writes==faulted);
 CHECK(atlas_ddr_exchange_mouse(&e2,0,0,0)!=0&&writes==faulted);
 atlas_ddr_exchange_close(&e2);
 CHECK(atlas_ddr_full_revoke(&s,50)==ATLAS_DDR_OK&&!s.reservation_required&&tx(2,2,0)==0);
 unsigned before=writes;
 CHECK(atlas_ddr_exchange_poll(&e)==ATLAS_SERVICE_LINK_ERROR);
 CHECK(atlas_ddr_exchange_key(&e,'X')!=0&&writes==before);
 CHECK(atlas_ddr_exchange_mouse(&e,0,0,0)!=0&&writes==before);
 atlas_ddr_exchange_close(&e);
 fprintf(stderr,"PASS full C lifecycle + real native sector read and keyboard + revoke; actual Avalon/Atlas CPU/guard/synthetic DDR, %u checks, %u reads %u writes\n",checks,reads,writes);return 0;
}
