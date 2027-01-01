#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "../Software/tools/atlas_boot_media_session.h"
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){fprintf(stderr,"FAIL %u: %s\n",__LINE__,#x);exit(1);}}while(0)
typedef struct {
    uint64_t epoch; bool live, direction, break_after_write, break_after_success;
    unsigned fence_calls, fence_limit, ops, reads, writes, data_reads, words, index, state, error, successes;
    unsigned cancel_after_words;
    uint32_t session, id, lba, shadow_session, shadow_id;
    uint16_t data[256];
} fixture;
static fixture fresh(void){return (fixture){.epoch=42,.live=true};}
static bool fence(void *c,uint64_t epoch){fixture*f=c;f->fence_calls++;return f->live&&epoch==f->epoch&&(!f->fence_limit||f->fence_calls<=f->fence_limit);}
static int rd(void*c,unsigned a,uint32_t*v){fixture*f=c;f->ops++;f->reads++;
 if(f->cancel_after_words&&f->words>=f->cancel_after_words&&f->state==36)f->state=32;
 switch(a){case ATLAS_HPS_STATE:*v=f->state|(f->direction&&(f->state&4)?2:0);break;case ATLAS_HPS_REQ_SESSION:*v=f->session;break;case ATLAS_HPS_REQ_ID:*v=f->id;break;case ATLAS_HPS_REQ_LBA:*v=f->lba;break;case ATLAS_HPS_SESSION:*v=f->shadow_session;break;case ATLAS_HPS_ID:*v=f->shadow_id;break;case ATLAS_HPS_STATUS:*v=0;break;case ATLAS_HPS_ERROR:*v=f->error;break;case ATLAS_HPS_DATA:f->data_reads++;return -1;default:return -1;}return 0;}
static int wr(void*c,unsigned a,uint32_t v){fixture*f=c;f->ops++;f->writes++;
 switch(a){case ATLAS_HPS_SESSION:f->shadow_session=v;break;case ATLAS_HPS_ID:f->shadow_id=v;break;
 case ATLAS_HPS_ACTION:
    if(v==ATLAS_HPS_ARM){CHECK(!f->state&&f->shadow_session);f->state=32;f->session=f->shadow_session;}
    else if(v==ATLAS_HPS_CLEAR_REJECT){}
    else if(v==ATLAS_HPS_CLAIM){CHECK(f->state==37&&f->shadow_session==f->session&&f->shadow_id==f->id);f->state=36;f->words=0;}
    else if(v==ATLAS_HPS_SUCCESS){CHECK(f->state==36&&!f->direction&&f->words==256);f->state=40;f->successes++;if(f->break_after_success)f->live=false;}
    else if((v&255)==ATLAS_HPS_FAIL){CHECK(f->state==36);f->state=56;f->error=v>>8;}
    else return -1;
    break;
 case ATLAS_HPS_INDEX:CHECK(f->state==36&&!f->direction&&v==f->words&&v<256);f->index=v;break;
 case ATLAS_HPS_DATA:CHECK(f->state==36&&!f->direction&&f->index==f->words&&v<=65535);f->data[f->words++]=(uint16_t)v;break;
 default:return -1;}
 if(f->break_after_write)f->live=false;
 return 0;
}
static void queue(fixture*f,uint32_t lba,bool write){CHECK(f->state==32||f->state==40||f->state==56);f->state=37;f->id++;f->direction=write;f->lba=lba;f->words=0;f->error=0;}
static atlas_service_result begin(atlas_boot_media_session*m,fixture*f,const char*p,const uint8_t*d){return atlas_boot_media_begin(m,(atlas_sector_bus){f,rd,wr},f,fence,42,123,p,d);}
static void expect_closed(atlas_boot_media_session*m,int fd,fixture*f,atlas_service_result cause){unsigned n=f->ops;CHECK(m->stage==ATLAS_BOOT_MEDIA_FAULTED&&m->disk.fd==-1&&!m->owns_disk);if(fd>=0){errno=0;CHECK(fcntl(fd,F_GETFD)==-1&&errno==EBADF);}CHECK(atlas_boot_media_poll(m)==cause&&f->ops==n);atlas_boot_media_stop(m);CHECK(m->stage==ATLAS_BOOT_MEDIA_FAULTED&&f->ops==n);}
static void data_ok(const fixture*f){for(unsigned w=0;w<256;w++){unsigned i=2*w;uint16_t v=(uint16_t)(((i*37+17)&255)|(((i+1)*37+17)&255)<<8);CHECK(f->data[w]==v);}}
int main(int argc,char**argv){CHECK(argc==3&&strlen(argv[2])==64);uint8_t d[32],bad[32];for(unsigned i=0;i<32;i++){unsigned x;CHECK(sscanf(argv[2]+2*i,"%2x",&x)==1);d[i]=(uint8_t)x;}memcpy(bad,d,32);bad[0]^=1;
 atlas_boot_media_session m=ATLAS_BOOT_MEDIA_INIT;fixture f=fresh();unsigned n;int fd;
 CHECK(begin(&m,&f,argv[1],bad)==ATLAS_SERVICE_PROTOCOL_ERROR&&m.image_attempted&&m.image_status==ATLAS_BOOT_DISK_DIGEST);CHECK(f.ops==0);expect_closed(&m,-1,&f,ATLAS_SERVICE_PROTOCOL_ERROR);CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_PROTOCOL_ERROR&&f.ops==0);
 m=(atlas_boot_media_session)ATLAS_BOOT_MEDIA_INIT;f=fresh();f.live=false;CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_LINK_ERROR&&f.ops==0&&!m.image_attempted);expect_closed(&m,-1,&f,ATLAS_SERVICE_LINK_ERROR);
 m=(atlas_boot_media_session)ATLAS_BOOT_MEDIA_INIT;f=fresh();f.fence_limit=1;CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_LINK_ERROR&&f.ops==0&&m.image_attempted&&m.image_status==ATLAS_BOOT_DISK_OK);expect_closed(&m,-1,&f,ATLAS_SERVICE_LINK_ERROR);
 m=(atlas_boot_media_session)ATLAS_BOOT_MEDIA_INIT;f=fresh();CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_ARMED&&m.stage==ATLAS_BOOT_MEDIA_RUNNING&&m.owns_disk&&m.service.readonly_boot);fd=m.disk.fd;CHECK(fd>=0&&(fcntl(fd,F_GETFL)&O_ACCMODE)==O_RDONLY);CHECK(atlas_boot_media_poll(&m)==ATLAS_SERVICE_IDLE);n=f.ops;CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_PROTOCOL_ERROR&&m.stage==ATLAS_BOOT_MEDIA_RUNNING&&f.ops==n);
 /* The original is modified without cooperating with the snapshot lock. */
 int orig=open(argv[1],O_RDWR);CHECK(orig>=0);uint8_t z=0;CHECK(pwrite(orig,&z,1,0)==1);CHECK(close(orig)==0);
 queue(&f,0,false);CHECK(atlas_boot_media_poll(&m)==ATLAS_SERVICE_COMPLETE&&f.successes==1&&f.words==256);data_ok(&f);
 queue(&f,0,true);CHECK(atlas_boot_media_poll(&m)==ATLAS_SERVICE_MEDIA_ERROR&&m.service.media_status==ATLAS_IMAGE_READ_ONLY&&f.error==ATLAS_IMAGE_READ_ONLY&&f.data_reads==0&&f.words==0);
 queue(&f,99,false);CHECK(atlas_boot_media_poll(&m)==ATLAS_SERVICE_MEDIA_ERROR&&m.service.media_status==ATLAS_IMAGE_BOUNDS&&f.error==ATLAS_IMAGE_BOUNDS);
 queue(&f,0,false);CHECK(atlas_boot_media_poll(&m)==ATLAS_SERVICE_COMPLETE&&f.successes==2);data_ok(&f);
 /* A canceled in-flight request is not replayed even if the transport
  * appears alive again. The immutable descriptor is closed before retry. */
 queue(&f,0,false);f.cancel_after_words=2;CHECK(atlas_boot_media_poll(&m)==ATLAS_SERVICE_STALE);CHECK(f.words==2&&f.successes==2);expect_closed(&m,fd,&f,ATLAS_SERVICE_STALE);n=f.ops;CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_PROTOCOL_ERROR&&f.ops==n);
 orig=open(argv[1],O_RDWR);CHECK(orig>=0);z=17;CHECK(pwrite(orig,&z,1,0)==1);CHECK(close(orig)==0);
 m=(atlas_boot_media_session)ATLAS_BOOT_MEDIA_INIT;f=fresh();CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_ARMED);fd=m.disk.fd;f.epoch=43;n=f.ops;CHECK(atlas_boot_media_poll(&m)==ATLAS_SERVICE_LINK_ERROR&&f.ops==n);expect_closed(&m,fd,&f,ATLAS_SERVICE_LINK_ERROR);
 m=(atlas_boot_media_session)ATLAS_BOOT_MEDIA_INIT;f=fresh();CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_ARMED);fd=m.disk.fd;f.break_after_success=true;queue(&f,0,false);CHECK(atlas_boot_media_poll(&m)==ATLAS_SERVICE_LINK_ERROR&&f.successes==1&&f.words==256);expect_closed(&m,fd,&f,ATLAS_SERVICE_LINK_ERROR);
 m=(atlas_boot_media_session)ATLAS_BOOT_MEDIA_INIT;f=fresh();f.break_after_write=true;CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_LINK_ERROR&&f.writes==1);expect_closed(&m,-1,&f,ATLAS_SERVICE_LINK_ERROR);
 m=(atlas_boot_media_session)ATLAS_BOOT_MEDIA_INIT;f=fresh();CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_ARMED);fd=m.disk.fd;n=f.ops;atlas_boot_media_stop(&m);CHECK(m.stage==ATLAS_BOOT_MEDIA_STOPPED&&m.disk.fd==-1&&!m.owns_disk&&f.ops==n);errno=0;CHECK(fcntl(fd,F_GETFD)==-1&&errno==EBADF);CHECK(atlas_boot_media_poll(&m)==ATLAS_SERVICE_PROTOCOL_ERROR&&f.ops==n);CHECK(begin(&m,&f,argv[1],d)==ATLAS_SERVICE_PROTOCOL_ERROR&&f.ops==n);
 m=(atlas_boot_media_session)ATLAS_BOOT_MEDIA_INIT;f=fresh();atlas_boot_media_stop(&m);CHECK(m.stage==ATLAS_BOOT_MEDIA_STOPPED&&f.ops==0&&begin(&m,&f,argv[1],d)==ATLAS_SERVICE_PROTOCOL_ERROR);
 m=(atlas_boot_media_session)ATLAS_BOOT_MEDIA_INIT;f=fresh();CHECK(atlas_boot_media_begin(&m,(atlas_sector_bus){&f,rd,wr},&f,fence,42,0,argv[1],d)==ATLAS_SERVICE_PROTOCOL_ERROR&&f.ops==0);expect_closed(&m,-1,&f,ATLAS_SERVICE_PROTOCOL_ERROR);
 printf("PASS immutable boot-media single lifetime %u checks, no physical access\n",checks);return 0;
}
