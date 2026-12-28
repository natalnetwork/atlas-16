/* Native full AtlasOS + ordered host service through actual RTL. Every
 * RAM/framebuffer observation is a read-only simulation probe, not MMIO. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "../Software/tools/atlas_ddr_exchange.h"
static unsigned checks,reads,writes,sectors;
static bool text854,native720,mode720,integrated_native,mode_only,files_only,graphics_only,monitor_only,monitor_buffer_only,monitor_symbols_only;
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
    unsigned limit=text854?250:50;
    for(;i<limit;++i){
        pump(e,500);
        if(ram(156)!=(uint16_t)before&&ram(146)==0&&ram(147)!=1)break;
    }
    CHECK(i<limit);
    pump(e,1200);
    CHECK(atlas_ddr_exchange_key(e,0)==0);
    for(i=0;i<limit&&ram(23)!=0;++i)pump(e,500);
    CHECK(i<limit);
}
static void published(atlas_ddr_exchange *e){
    for(unsigned i=0;i<300;++i){
        unsigned st=tx(7,0,0);
        CHECK(!(st&4));
        if(st==9&&ram(13619)==0&&ram(13609)==0)return;
        if(e)pump(e,10000);else tick(10000);
    }
    CHECK(false);
}
static void cell_text(unsigned row,unsigned col,const char *s){
    CHECK(row<34&&col+strlen(s)<=106);
    for(unsigned i=0;s[i];++i)CHECK(tx(6,row*106+col+i,0)==(0x1e00u|(unsigned char)s[i]));
}
static void command(atlas_ddr_exchange *e,const char *s,unsigned count,unsigned outcome){
    for(const char *p=s;*p;++p)key(e,(unsigned char)*p);
    key(e,128);
    unsigned i=0;
    const unsigned limit=graphics_only?15000u:3000u;
    for(;i<limit;++i){
        pump(e,1000);
        if(ram(155)==1&&ram(187)==count&&ram(146)==0&&ram(147)!=1)break;
    }
    CHECK(i<limit);CHECK(ram(188)==outcome);CHECK(ram(157)==0&&ram(158)==0);
    if(text854)published(e);
    fprintf(stderr,"native command %s: result %u, completed sectors %u\n",s,outcome,sectors);
}
static void text(unsigned row,unsigned col,const char *s,const uint16_t *font){
    for(unsigned i=0;s[i];i++)for(unsigned y=0;y<8;y++){
        unsigned off=(32+row*8+y)*32+col+i;
        CHECK(screen(off)==font[((unsigned char)s[i]-32)*8+y]);
    }
}
int main(int argc,char **argv){
    CHECK(argc>=4&&argc<=10);
    bool catalog=false;
    for(int arg=5;arg<argc;++arg){
        if(strcmp(argv[arg],"--text854")==0&&!text854)text854=true;
        else if(strcmp(argv[arg],"--text720")==0&&!text854){text854=true;native720=true;}
        else if(strcmp(argv[arg],"--catalog")==0&&!catalog)catalog=true;
        else if(strcmp(argv[arg],"--mode720")==0&&!mode720)mode720=true;
        else if(strcmp(argv[arg],"--integrated-native")==0&&!integrated_native)integrated_native=true;
        else if(strcmp(argv[arg],"--mode-only")==0&&!mode_only)mode_only=true;
        else if(strcmp(argv[arg],"--files-only")==0&&!files_only)files_only=true;
        else if(strcmp(argv[arg],"--graphics-only")==0&&!graphics_only)graphics_only=true;
        else if(strcmp(argv[arg],"--monitor-only")==0&&!monitor_only)monitor_only=true;
        else if(strcmp(argv[arg],"--monitor-buffer-only")==0&&!monitor_buffer_only)monitor_buffer_only=true;
        else if(strcmp(argv[arg],"--monitor-symbols-only")==0&&!monitor_symbols_only)monitor_symbols_only=true;
        else CHECK(false);
    }
    CHECK(!integrated_native||(native720&&mode720));
    CHECK(!(mode_only&&files_only)&&(!(mode_only||files_only)||integrated_native));
    CHECK(!mode_only||!catalog);
    CHECK(!(monitor_only||monitor_buffer_only||monitor_symbols_only)||(native720&&!catalog&&!graphics_only&&!mode_only&&!files_only));
    CHECK(!graphics_only||(integrated_native&&!mode_only&&!files_only&&!catalog));
    const char *program_text=argc>=5?argv[4]:"PC EXCHANGE DEMO";
    static uint16_t rom[32768],font[768];unsigned n=0,v;
    FILE *f=fopen(argv[1],"r");CHECK(f);
    while(fscanf(f,"%x",&v)==1){CHECK(n<32768&&v<=65535);rom[n++]=(uint16_t)v;}
    CHECK(feof(f)&&fclose(f)==0&&(text854?n>9000:n>10000));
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
    const unsigned boot_limit=graphics_only?15000u:1000u;
    for(;i<boot_limit&&ram(155)!=1;++i)tick(1000);
    CHECK(i<boot_limit&&ram(16)==0x1601&&ram(20)==2);
    if(graphics_only)CHECK(ram(13722)==2&&ram(13747)==0&&ram(13746)==0&&tx(9,0,0)==0x8000);
    CHECK(atlas_ddr_exchange_arm(&e,&g,argv[2],0x7e1420u)==ATLAS_SERVICE_ARMED);
    if(catalog){
        // Test harness only: publish the next immutable version after the
        // existing read-only descriptor has been bound to this run.
        puts("PUBLISH");fflush(stdout);
        unsigned acknowledged;CHECK(scanf("%u",&acknowledged)==1&&acknowledged==1);
    }
    if(text854){published(&e);cell_text(0,0,"ATLAS16");cell_text(1,0,"ATLAS> ");}else text(0,0,"ATLAS> ",font);
    if(monitor_symbols_only){
        command(&e,"PUT @EXIT",1,62);CHECK(ram(14140)==1&&ram(14143)==1&&ram(14200)==0&&ram(14624)==1);
        command(&e,"LIST 0",2,65);
        command(&e,"PUT 0;JMP",3,56);CHECK(ram(14201)==0xea87);
        command(&e,"LABEL EXIT",4,63);CHECK(ram(14140)==2&&ram(14200)==2&&ram(14624)==0);
        command(&e,"LIST 0",5,57);
        command(&e,"ASM @SCREEN",6,52);
        command(&e,"CLR",7,58);CHECK(ram(14140)==0&&ram(14143)==0);
        const char *messages[]={"FORWARD LABEL","UNRESOLVED LABEL","0xEA87","LABEL DEFINED","@2","0x4000","MONITOR CLEARED"};
        bool found[7]={false,false,false,false,false,false,false};
        for(unsigned row=0;row<34;++row)
            for(unsigned j=0;j<7;++j){
                bool equal=true;
                for(unsigned c=0;messages[j][c];++c)
                    if(tx(6,row*106+c,0)!=(0x1e00u|(unsigned char)messages[j][c])){equal=false;break;}
                if(equal)found[j]=true;
            }
        for(unsigned j=0;j<7;++j)CHECK(found[j]);
        CHECK(sectors==0);
        fprintf(stderr,"PASS native named labels and forward fixups via keyboard and console cells\n");
    }else if(monitor_buffer_only){
        command(&e,"PUT @42",1,56);CHECK(ram(14140)==1&&ram(14200)==42);
        command(&e,"PUT D=A",2,56);CHECK(ram(14140)==2&&ram(14201)==0xec10);
        command(&e,"LIST 1",3,57);CHECK(ram(14140)==2);
        command(&e,"LEN",4,59);CHECK(ram(14140)==2);
        command(&e,"CLR",5,58);CHECK(ram(14140)==0);
        command(&e,"LIST 0",6,61);CHECK(ram(14140)==0);
        const char *messages[]={"0x002A","0xEC10","D=A","WORDS 2","MONITOR CLEARED","MONITOR RANGE"};
        bool found[6]={false,false,false,false,false,false};
        for(unsigned row=0;row<34;++row)
            for(unsigned j=0;j<6;++j){
                bool equal=true;
                for(unsigned c=0;messages[j][c];++c)
                    if(tx(6,row*106+c,0)!=(0x1e00u|(unsigned char)messages[j][c])){equal=false;break;}
                if(equal)found[j]=true;
            }
        for(unsigned j=0;j<6;++j)CHECK(found[j]);
        CHECK(sectors==0);
        fprintf(stderr,"PASS actual native monitor staging via keyboard and native console cells\n");
    }else if(monitor_only){
        command(&e,"ASM @32767",1,52);
        command(&e,"ASM D=M+1;JGT",2,52);
        command(&e,"DISASM 0xFDD1",3,53);
        command(&e,"ASM @32768",4,54);
        command(&e,"DISASM 8000",5,54);
        const char *messages[]={"0x7FFF","0xFDD1","D=M+1;JGT","MONITOR SYNTAX"};
        bool found[4]={false,false,false,false};
        for(unsigned row=0;row<34;++row)
            for(unsigned j=0;j<4;++j){
                bool equal=true;
                for(unsigned c=0;messages[j][c];++c)
                    if(tx(6,row*106+c,0)!=(0x1e00u|(unsigned char)messages[j][c])){equal=false;break;}
                if(equal)found[j]=true;
            }
        for(unsigned j=0;j<4;++j)CHECK(found[j]);
        CHECK(sectors==0);
        fprintf(stderr,"PASS actual native monitor via keyboard and native console cells\n");
    }else if(graphics_only){
        command(&e,"MOUNT",1,6);CHECK(ram(189)==1&&ram(245)==2);
        command(&e,"RUN BAD.ATX",2,46);
        CHECK(ram(9217)==7&&ram(9218)==0&&ram(9219)==0&&ram(13963)==0);
        CHECK(tx(11,0,0)==0&&tx(11,1,0)==0&&tx(9,0,0)==0x8000);
        command(&e,"RUN HELLO.ATX",3,19);
        CHECK(ram(9217)==1&&ram(9218)==42&&ram(9219)==12);
        CHECK(ram(13722)==0&&ram(13747)==0&&ram(13963)==0&&ram(13744)==0);
        CHECK(tx(11,0,0)==204960u&&tx(11,1,0)==16u&&tx(11,2,0)>0);
        CHECK(tx(9,1,0)==0x8004);
        command(&e,"MODE TEXT",4,40);CHECK(tx(9,0,0)==0x8000);
        // Hidden console output already published, then displayed on MODE TEXT.
        bool saw_graphics=false,saw_return=false,saw_fault=false;
        const char *messages[3]={"GRAPHICS OK","RUN OK 0x002A","ATX GFX"};
        bool *found[3]={&saw_graphics,&saw_return,&saw_fault};
        for(unsigned row=0;row<34u;++row)
            for(unsigned m=0;m<3u;++m){
                bool equal=true;
                for(unsigned col=0;messages[m][col];++col)
                    if(tx(6,row*106+col,0)!=(0x1e00u|(unsigned char)messages[m][col])){equal=false;break;}
                if(equal)*found[m]=true;
            }
        CHECK(saw_graphics&&saw_return&&saw_fault);
        fprintf(stderr,"PASS native graphics shell: exact full clear and patch, IRQs=%u, visible graphics and restored text\n",tx(11,2,0));
    }else if(mode_only){
        command(&e,"MODE",1,40);CHECK(tx(9,0,0)==0x8000);
        command(&e,"mode graphics",2,41);CHECK(tx(9,1,0)==0x8004);
        command(&e,"MODE",3,41);CHECK(tx(9,1,0)==0x8004);
        command(&e,"MODE TEXT",4,40);CHECK(tx(9,0,0)==0x8000);
        command(&e,"MODE 9",5,3);CHECK(tx(9,0,0)==0x8000);
    }else{
    command(&e,"MOUNT",1,6);CHECK(ram(189)==1&&ram(245)==2);if(text854)cell_text(2,0,"MOUNT OK");else text(1,0,"MOUNT OK",font);
    command(&e,"TYPE LETTER.TXT",2,7);if(text854)cell_text(4,0,"WINDOWS AND LINUX SAY HELLO");else text(3,0,"WINDOWS AND LINUX SAY HELLO",font);
    command(&e,"RUN HELLO.ATX",3,19);CHECK(ram(9217)==1&&ram(9218)==42);
    if(text854){
        cell_text(7,0,program_text);cell_text(9,0,"RUN OK 0x002A");
        command(&e,"DIR",4,16);CHECK(ram(246)==2);
        cell_text(0,0,"HELLO.ATX");cell_text(0,26,"LETTER.TXT");cell_text(1,0,"ATLAS> ");
        for(unsigned j=0;j<3604;++j){unsigned c=tx(6,j,0);CHECK((c&0xff00)==0x1e00&&(c&0xff)>=32);}
        if(native720)CHECK(tx(8,0,0)==252);
        if(mode720&&!files_only){
            command(&e,"MODE",5,40);CHECK(tx(9,0,0)==0x8000);
            command(&e,"mode graphics",6,41);CHECK(tx(9,1,0)==0x8004);
            command(&e,"MODE",7,41);CHECK(tx(9,1,0)==0x8004);
            command(&e,"MODE TEXT",8,40);CHECK(tx(9,0,0)==0x8000);
            command(&e,"MODE 9",9,3);CHECK(tx(9,0,0)==0x8000);
        }
    }else{text(6,0,program_text,font);text(8,0,"RUN OK 0x002A",font);}
    }
    CHECK(sectors==((mode_only||monitor_only||monitor_buffer_only||monitor_symbols_only)?0:6));
    if(integrated_native){
        uint32_t beats=tx(10,0,0),lines=tx(10,1,0);
        CHECK(beats>204960u&&lines>12810u);
        fprintf(stderr,"PASS real integrated native renderer read actual guarded DDR: %u word responses, %u modeled green native lines\n",beats,lines);
    }
    CHECK(atlas_ddr_full_revoke(&g,50)==ATLAS_DDR_OK&&!g.reservation_required);
    if(integrated_native)CHECK(tx(10,2,0)==1);
    unsigned old=writes;
    CHECK(atlas_ddr_exchange_poll(&e)==ATLAS_SERVICE_LINK_ERROR&&atlas_ddr_exchange_key(&e,65)!=0&&writes==old);
    atlas_ddr_exchange_close(&e);
    fprintf(stderr,"PASS real native AtlasOS %s through ordered C HPS exchange service: %u checks, %u reads %u writes %u sectors\n",monitor_symbols_only?"native forward labels":monitor_buffer_only?"PUT/LIST/LEN/CLR and native console":monitor_only?"ASM/DISASM and native console":graphics_only?"AtlasFS RUN graphics and timer IRQs":mode_only?"MODE and native graphics":files_only?"MOUNT TYPE RUN 42 DIR and native glyphs":"MOUNT TYPE RUN 42 and framebuffer glyphs",checks,reads,writes,sectors);
    return 0;
}
