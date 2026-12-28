#include "atlas_terminal_input.h"
#include <assert.h>
#include <stdio.h>
typedef struct{unsigned n;uint16_t keys[64];int fail;} Sink;
static int sink(void *ctx,uint16_t key){
    Sink*s=ctx;s->keys[s->n++]=key;return s->fail;
}
int main(void){
    Sink s={0};atlas_terminal_input t={0};
    assert(atlas_terminal_feed(&t,'A',0)==0);
    assert(atlas_terminal_feed(&t,'A',0)==0);
    assert(atlas_terminal_feed(&t,13,0)==0);
    assert(atlas_terminal_tick(&t,0,sink,&s)==0&&s.n==1&&s.keys[0]=='A');
    assert(atlas_terminal_tick(&t,39,sink,&s)==0&&s.n==1);
    assert(atlas_terminal_tick(&t,40,sink,&s)==0&&s.n==2&&s.keys[1]==0);
    assert(atlas_terminal_tick(&t,80,sink,&s)==0&&s.keys[2]=='A');
    assert(atlas_terminal_tick(&t,120,sink,&s)==0&&s.keys[3]==0);
    assert(atlas_terminal_tick(&t,160,sink,&s)==0&&s.keys[4]==128);
    assert(atlas_terminal_tick(&t,200,sink,&s)==0&&s.keys[5]==0);
    assert(atlas_terminal_feed(&t,27,240)==0&&atlas_terminal_feed(&t,'[',241)==0&&atlas_terminal_feed(&t,'A',242)==0);
    assert(atlas_terminal_tick(&t,280,sink,&s)==0&&s.n==6);
    assert(atlas_terminal_feed(&t,27,300)==0);
    assert(atlas_terminal_tick(&t,329,sink,&s)==0&&s.n==6);
    assert(atlas_terminal_tick(&t,330,sink,&s)==0&&s.keys[6]==140);
    assert(atlas_terminal_tick(&t,370,sink,&s)==0&&s.keys[7]==0);
    assert(atlas_terminal_feed(&t,127,410)==0&&atlas_terminal_tick(&t,410,sink,&s)==0&&s.keys[8]==129);
    assert(atlas_terminal_tick(&t,450,sink,&s)==0&&s.keys[9]==0);
    assert(atlas_terminal_feed(&t,27,490)==0&&atlas_terminal_feed(&t,'O',491)==0&&atlas_terminal_feed(&t,'P',492)==0);
    assert(atlas_terminal_tick(&t,530,sink,&s)==0&&s.n==10);
    assert(atlas_terminal_feed(&t,27,550)==0&&atlas_terminal_feed(&t,'X',552)==0);
    assert(atlas_terminal_tick(&t,552,sink,&s)==0&&s.keys[10]==140);
    assert(atlas_terminal_tick(&t,592,sink,&s)==0&&s.keys[11]==0);
    assert(atlas_terminal_tick(&t,632,sink,&s)==0&&s.keys[12]=='X');
    s.fail=1;assert(atlas_terminal_tick(&t,672,sink,&s)==-1&&s.n==14);
    assert(atlas_terminal_tick(&t,712,sink,&s)==-1&&s.n==14);
    atlas_terminal_input full={0};
    for(unsigned i=0;i<ATLAS_TERM_QUEUE;i++)assert(atlas_terminal_feed(&full,'a',1)==0);
    assert(atlas_terminal_feed(&full,'b',1)==-1);
    puts("PASS bounded terminal keyboard queue, held/released key timing, ESC-vs-CSI, terminal sink fault");return 0;
}
