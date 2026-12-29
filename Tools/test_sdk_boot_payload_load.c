/* Exact packaged ROM through the production guarded loader, mock bus only. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../Software/tools/atlas_ddr_full_host.h"
#include ATLAS_ROM_HEADER
#define N (sizeof atlas_boot_rom/sizeof *atlas_boot_rom)
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);exit(1);}}while(0)
enum {HOLD=1u<<21,VERIFIED=1u<<19,ACTIVE=1u<<16,DRAINED=1u<<18,Q=1u<<17};
typedef struct {uint32_t flags,base,staged;bool cpu_halt,corrupt;unsigned writes,loads,runs;uint16_t addr,data,rom[32768];} fixture;
static void fresh(fixture *f,bool corrupt){
 memset(f,0,sizeof *f);f->flags=HOLD|DRAINED|Q;f->cpu_halt=true;f->corrupt=corrupt;
 for(unsigned i=0;i<32768;i++)f->rom[i]=0xdead;
}
static int rd(void *ctx,unsigned a,uint32_t *v){
 fixture *f=ctx;
 switch(a){case 31:*v=0x41543136;break;case 30:*v=0x10000;break;
 case 0:*v=0x41544400|((f->flags&HOLD)?0x31:0);break;
 case 1:*v=0xd3000001|f->flags|(f->cpu_halt?2:0);break;
 case 11:*v=(f->flags&HOLD)?f->base:0x8080;break;case 2:*v=f->addr;break;
 case 3:*v=f->data^(f->corrupt&&f->addr==N-1?1u:0u);break;default:CHECK(0);}
 return 0;
}
static int wr(void *ctx,unsigned a,uint32_t v){
 fixture *f=ctx;f->writes++;
 if(a==3&&(f->flags&HOLD)){CHECK(!(f->flags&ACTIVE));f->staged=v;return 0;}
 if(a==0&&v==0xa716dd11){f->base=f->staged>>5;f->flags=ACTIVE|VERIFIED|HOLD|DRAINED;return 0;}
 if(a==0&&v==0xa716dd13){f->flags=VERIFIED|ACTIVE|DRAINED;f->cpu_halt=true;return 0;}
 if(a==0&&v==0xa716dd12){f->flags=HOLD|DRAINED|Q;f->base=0;f->cpu_halt=true;return 0;}
 CHECK((f->flags&(ACTIVE|VERIFIED|HOLD))==(ACTIVE|VERIFIED));
 if(a==0&&v==4){f->cpu_halt=true;return 0;}
 if(a==0&&v==2){CHECK(f->cpu_halt&&f->addr==f->loads&&f->addr<N);CHECK(f->data==atlas_boot_rom[f->addr]);f->rom[f->addr]=f->data;f->loads++;return 0;}
 if(a==0&&v==6){CHECK(f->loads==N);f->runs++;f->cpu_halt=false;return 0;}
 if(a==2){CHECK(f->cpu_halt&&v<N);f->addr=(uint16_t)v;return 0;}
 if(a==3){CHECK(f->cpu_halt&&v<=65535);f->data=(uint16_t)v;return 0;}
 CHECK(0);return -1;
}
int main(void){
 static fixture f;CHECK(N==ATLAS_EXPECTED_ROM_WORDS);
 atlas_sector_bus bus={&f,rd,wr};
 atlas_ddr_window_proof p={0x30000000,0x08000000,true,true,true,true,true,true};
 for(unsigned corrupt=0;corrupt<2;corrupt++){
   fresh(&f,corrupt);atlas_ddr_full_session s=ATLAS_DDR_FULL_SESSION_INIT;
   CHECK(atlas_ddr_full_load(&s,atlas_boot_rom,N,true)==ATLAS_LOAD_HOLD_UNCONFIRMED&&f.writes==0);
   CHECK(atlas_ddr_full_arm(&s,bus,p,3)==ATLAS_DDR_OK&&atlas_ddr_full_start(&s,3)==ATLAS_DDR_OK);
   atlas_load_result r=atlas_ddr_full_load(&s,atlas_boot_rom,N,true);
   if(corrupt){CHECK(r==ATLAS_LOAD_TRANSFER_FAILED&&f.loads==N-1&&f.runs==0&&f.cpu_halt&&s.reservation_required);}
   else{CHECK(r==ATLAS_LOAD_OK&&f.loads==N&&f.runs==1&&!f.cpu_halt&&atlas_ddr_full_guest_active(&s));}
   CHECK(!memcmp(f.rom,atlas_boot_rom,f.loads*sizeof(uint16_t)));
   for(unsigned i=f.loads;i<32768;i++)CHECK(f.rom[i]==0xdead);
   CHECK(atlas_ddr_full_revoke(&s,3)==ATLAS_DDR_OK&&!s.reservation_required);
 }
 printf("PASS exact SDK %zu-word production guarded loader mock %u checks, late corruption prevented RUN\n",N,checks);
 return 0;
}
