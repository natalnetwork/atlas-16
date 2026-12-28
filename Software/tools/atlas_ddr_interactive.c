#define _POSIX_C_SOURCE 200809L
#include "atlas_ddr_interactive.h"
#include "atlas_ddr_exchange.h"
#include "atlas_linux_mouse.h"
#include "atlas_terminal_input.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <string.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>
static int key_sink(void *ctx,uint16_t k){return atlas_ddr_exchange_key(ctx,k);}
static int mouse_sink(void *ctx,uint16_t x,uint16_t y,uint16_t b){return atlas_ddr_exchange_mouse(ctx,x,y,b);}
static bool time_ms(uint64_t *now){
    struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)||t.tv_sec<0||t.tv_nsec<0)return false;
    *now=(uint64_t)t.tv_sec*1000u+(uint64_t)t.tv_nsec/1000000u;return true;
}
static bool new_token(uint32_t *token){
    int fd=open("/dev/urandom",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0)return false;
    size_t got=0;unsigned char *p=(unsigned char *)token;
    while(got<sizeof *token){
        ssize_t n=read(fd,p+got,sizeof *token-got);
        if(n<0&&errno==EINTR)continue;
        if(n<=0)break;
        got+=(size_t)n;
    }
    close(fd);return got==sizeof *token&&*token!=0;
}
int atlas_ddr_interactive_run(atlas_ddr_full_session *guest,const char *snapshot,
    const char *mouse_path,volatile sig_atomic_t *stop,bool (*still_live)(void *),void *proof_context){
    if(!guest||!snapshot||!mouse_path||!stop||!*mouse_path||
       (strcmp(mouse_path,"-")&&!atlas_linux_mouse_path(mouse_path))||
       !still_live||!isatty(STDIN_FILENO)){
        // Stop is checked explicitly below; no device / service started.
        return -1;
    }
    if(*stop||!still_live(proof_context))return -1;
    struct termios original,mode;
    uint32_t token;uint64_t started,now;
    if(tcgetattr(STDIN_FILENO,&original)||!new_token(&token)||!time_ms(&started))return -1;
    mode=original;mode.c_lflag&=(tcflag_t)~(ICANON|ECHO);mode.c_lflag|=ISIG;mode.c_cc[VINTR]=3;mode.c_cc[VMIN]=0;mode.c_cc[VTIME]=0;
    if(tcsetattr(STDIN_FILENO,TCSANOW,&mode))return -1;
    int rc=-1;
    atlas_ddr_exchange exchange=ATLAS_DDR_EXCHANGE_INIT;
    atlas_linux_mouse mouse=ATLAS_LINUX_MOUSE_INIT;
    atlas_terminal_input terminal={0};
    if(atlas_ddr_exchange_arm(&exchange,guest,snapshot,token)!=ATLAS_SERVICE_ARMED)goto done;
    if(strcmp(mouse_path,"-")&&atlas_linux_mouse_open(&mouse,mouse_path,mouse_sink,&exchange)){
        fputs("Selected relative mouse not available or rejected. No automatic device scan.\n",stderr);goto done;
    }
    puts("Protected AtlasOS guest RUN. Type keys in this SSH terminal; Ctrl-C revokes. Read-only image, 600-second limit.");fflush(stdout);
    uint64_t last_proof=started;rc=0;
    while(!*stop){
        if(!time_ms(&now)||now<started){rc=-1;break;}
        if(now-started>=600000u)break;
        if(now-last_proof>=5000u){
            if(!still_live(proof_context)){rc=-1;break;}last_proof=now;
        }
        atlas_service_result r=atlas_ddr_exchange_poll(&exchange);
        if(r!=ATLAS_SERVICE_IDLE&&r!=ATLAS_SERVICE_COMPLETE&&r!=ATLAS_SERVICE_MEDIA_ERROR){rc=-1;break;}
        if(mouse.fd>=0){
            int mr=atlas_linux_mouse_pump(&mouse,64);
            if(mr<0){rc=-1;break;}
            if(mr>0){fputs("Mouse detached or input dropped. No automatic reopen; keyboard remains available.\n",stderr);}
        }
        if(!time_ms(&now)||atlas_terminal_tick(&terminal,now,key_sink,&exchange)){rc=-1;break;}
        unsigned room=ATLAS_TERM_QUEUE-terminal.count;
        struct pollfd p={.fd=STDIN_FILENO,.events=room>2?POLLIN:0};
        int pr=poll(&p,1,5);
        if(pr<0){if(errno==EINTR)continue;rc=-1;break;}
        if(p.revents&(POLLERR|POLLHUP|POLLNVAL))break;
        if((p.revents&POLLIN)&&room>2){
            unsigned char buf[64];size_t limit=room-2u;if(limit>sizeof buf)limit=sizeof buf;
            ssize_t n=read(STDIN_FILENO,buf,limit);
            if(n<0){if(errno==EINTR||errno==EAGAIN)continue;rc=-1;break;}
            if(n==0)break;
            if(!time_ms(&now)){rc=-1;break;}
            for(ssize_t i=0;i<n;++i)if(atlas_terminal_feed(&terminal,buf[i],now)){rc=-1;break;}
            if(rc)break;
        }
    }
done:
    // On uncertain transport/proof do not retry input; the caller revokes.
    if(!rc&&!still_live(proof_context))rc=-1;
    if(!rc&&terminal.current&&atlas_ddr_exchange_key(&exchange,0))rc=-1;
    if(!rc&&atlas_linux_mouse_close(&mouse))rc=-1;
    if(rc)atlas_linux_mouse_abort(&mouse);
    atlas_ddr_exchange_close(&exchange);
    if(tcsetattr(STDIN_FILENO,TCSANOW,&original))rc=-1;
    return rc;
}
