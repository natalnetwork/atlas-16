#define _XOPEN_SOURCE 600
#include "atlas_ddr_interactive.h"
#include "atlas_ddr_exchange.h"
#include <assert.h>
#include <pty.h>
#include <stdio.h>
#include <string.h>
#include <termios.h>
#include <unistd.h>
static int master,polls,fault,closed,proof_calls,lose_proof;
static uint16_t keys[32];static unsigned n;
static volatile sig_atomic_t stop;
atlas_service_result atlas_ddr_exchange_arm(atlas_ddr_exchange *e,atlas_ddr_full_session *g,const char *s,uint32_t token){
    assert(e&&g&&!strcmp(s,"fixture.img")&&token);return ATLAS_SERVICE_ARMED;
}
atlas_service_result atlas_ddr_exchange_poll(atlas_ddr_exchange *e){
    assert(e);++polls;
    if(polls==1)assert(write(master,"AA\r",3)==3);
    if(fault&&polls==3)return ATLAS_SERVICE_PROTOCOL_ERROR;
    if(polls>80)stop=1;
    return ATLAS_SERVICE_IDLE;
}
int atlas_ddr_exchange_key(atlas_ddr_exchange*e,uint16_t key){
    assert(e&&n<32);keys[n++]=key;return 0;
}
int atlas_ddr_exchange_mouse(atlas_ddr_exchange*e,uint16_t x,uint16_t y,uint16_t b){
    (void)e;(void)x;(void)y;(void)b;assert(!"mouse disabled");return -1;
}
void atlas_ddr_exchange_close(atlas_ddr_exchange*e){assert(e);++closed;}
static bool proof(void *ctx){++proof_calls;return ctx!=NULL&&(!lose_proof||proof_calls==1);}
int main(void){
    int slave,old=dup(STDIN_FILENO);
    assert(old>=0&&openpty(&master,&slave,NULL,NULL,NULL)==0&&dup2(slave,STDIN_FILENO)>=0);
    struct termios before,after;assert(tcgetattr(slave,&before)==0);
    atlas_ddr_full_session g=ATLAS_DDR_FULL_SESSION_INIT;
    assert(atlas_ddr_interactive_run(&g,"fixture.img","/tmp/not-device",&stop,proof,&g)==-1&&polls==0);
    assert(atlas_ddr_interactive_run(&g,"fixture.img","-",&stop,proof,&g)==0&&closed==1);
    assert(n==6&&keys[0]=='A'&&keys[1]==0&&keys[2]=='A'&&keys[3]==0&&keys[4]==128&&keys[5]==0);
    assert(tcgetattr(slave,&after)==0&&before.c_lflag==after.c_lflag&&before.c_iflag==after.c_iflag);
    stop=0;polls=0;fault=1;n=0;
    assert(atlas_ddr_interactive_run(&g,"fixture.img","-",&stop,proof,&g)==-1&&closed==2);
    assert(n<=1); /* No cleanup key write after uncertain exchange. */
    assert(tcgetattr(slave,&after)==0&&before.c_lflag==after.c_lflag);
    stop=0;polls=0;fault=0;n=0;proof_calls=0;lose_proof=1;
    assert(atlas_ddr_interactive_run(&g,"fixture.img","-",&stop,proof,&g)==-1&&closed==3&&proof_calls==2);
    assert(dup2(old,STDIN_FILENO)>=0);close(old);close(slave);close(master);
    puts("PASS owner interactive loop via synthetic tty, repeated key press/release, fault cleanup and terminal restoration; no real MMIO");return 0;
}
