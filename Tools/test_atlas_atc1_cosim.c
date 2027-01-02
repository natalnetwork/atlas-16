/* POSIX pipe adapter for the real Icarus ATC1 fixture, never physical IO. */
#define _POSIX_C_SOURCE 200809L
#include "../Software/tools/atlas_atc1_loader.h"
#include <assert.h>
#include <inttypes.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
struct stream {FILE *tx,*rx;unsigned revoked_submits,revoked_acks,revoked_retires;bool revoke_ok;unsigned submits_seen,acks_seen,observes_seen;atlas_atc1_snapshot last;};
static void hex(const uint8_t b[32],char out[65])
{
 static const char d[]="0123456789abcdef";
 for(unsigned i=0;i<32;i++){out[2*i]=d[b[i]>>4];out[2*i+1]=d[b[i]&15];}out[64]=0;
}
static int unhex(const char *s,uint8_t out[32])
{
 if(strlen(s)!=64)return -1;
 for(unsigned i=0;i<32;i++){
  char b[3]={s[2*i],s[2*i+1],0};char *end;
  if(strspn(b,"0123456789abcdefABCDEF")!=2)return -1;
  out[i]=(uint8_t)strtoul(b,&end,16);if(*end)return -1;
 }
 return 0;
}
static int line(struct stream *s,char out[512])
{
 if(fflush(s->tx)||!fgets(out,512,s->rx)||!strchr(out,'\n'))return -1;
 if(!strncmp(out,"FATAL",5)||!strncmp(out,"ERROR",5))fprintf(stderr,"fixture error: %s",out);
 return 0;
}
static int observe(void *ctx,atlas_atc1_snapshot *o)
{
 struct stream *s=ctx;char text[512],pin[65],digest[65],extra;
 if(fputs("S\n",s->tx)==EOF||line(s,text))return -1;
 if(sscanf(text,"S %8" SCNx32 " %8" SCNx32 " %8" SCNx32 " %8" SCNx32
  " %8" SCNx32 " %8" SCNx32 " %8" SCNx32 " %8" SCNx32 " %16" SCNx64 " %64s %64s %c",
  &o->capability,&o->epoch,&o->sequence,&o->phase,&o->pages,&o->written,&o->verified,&o->flags,&o->lease_id,pin,digest,&extra)!=11){fprintf(stderr,"bad snapshot: %s",text);return -1;}
 int rc=unhex(pin,o->trusted_digest)||unhex(digest,o->verified_digest)?-1:0;
 if(!rc){s->observes_seen++;s->last=*o;}else fprintf(stderr,"bad digest snapshot: %s",text);return rc;
}
static int reply(struct stream *s,atlas_atc1_response *o)
{
 char text[512],extra;uint32_t word;
 if(line(s,text)||sscanf(text,"R %8" SCNx32 " %8" SCNx32 " %8" SCNx32 " %4" SCNx32 " %c",
       &o->epoch,&o->sequence,&o->code,&word,&extra)!=4||word>65535)return -1;
 o->word=(uint16_t)word;return 0;
}
static int submit(void *ctx,const atlas_atc1_request *r,atlas_atc1_response *o)
{
 struct stream *s=ctx;char pin[65];s->submits_seen++;hex(r->digest,pin);
 if(fprintf(s->tx,"T %x %08" PRIx32 " %08" PRIx32 " %x %x %04x %s\n",
            r->opcode,r->epoch,r->sequence,r->pages,r->address,(unsigned)r->word,pin)<0)return -1;
 return reply(s,o);
}
static int read_reply(void *ctx,atlas_atc1_response *o)
{
 struct stream *s=ctx;if(fputs("R\n",s->tx)==EOF)return -1;return reply(s,o);
}
static int ack(void *ctx,const atlas_atc1_response *r)
{
 struct stream *s=ctx;char text[512];s->acks_seen++;
 if(fprintf(s->tx,"A %08" PRIx32 " %08" PRIx32 " %08" PRIx32 " %04x\n",
            r->epoch,r->sequence,r->code,(unsigned)r->word)<0||line(s,text))return -1;
 return strcmp(text,"A 0\n")?-1:0;
}
static int heartbeat(void *ctx)
{
 struct stream *s=ctx;char text[512];
 return fputs("P\n",s->tx)==EOF||line(s,text)||strcmp(text,"P 0\n")?-1:0;
}
static void revoke(void *ctx)
{
 struct stream *s=ctx;char text[512],extra;
 if(fputs("X\n",s->tx)!=EOF&&!line(s,text)&&sscanf(text,"X %u %u %u %c",&s->revoked_submits,&s->revoked_acks,&s->revoked_retires,&extra)==3)s->revoke_ok=true;
}
int main(int argc,char **argv)
{
 if(argc!=7)return 2;
 char *end;long fault=strtol(argv[6],&end,10);if(*end||fault<0||fault>4)return 2;
 uint8_t *image=malloc(2*ATLAS_ATC1_WORDS),pin[32];
 if(!image)return 2;
 FILE *f=fopen(argv[5],"rb");
 if(!f||fread(image,1,2*ATLAS_ATC1_WORDS,f)!=2*ATLAS_ATC1_WORDS||fgetc(f)!=EOF)return 2;
 fclose(f);
 if(unhex("2108df296e8a8d3b35fe91f951d5eec08c21a1fe1fca197cc5a9f53a31105931",pin))return 2;
 int to[2],from[2];if(pipe(to)||pipe(from))return 2;
 if(signal(SIGPIPE,SIG_IGN)==SIG_ERR)return 2;
 pid_t pid=fork();if(pid<0)return 2;
 if(pid==0){
  close(to[1]);close(from[0]);if(dup2(to[0],STDIN_FILENO)<0||dup2(from[1],STDOUT_FILENO)<0)_exit(3);
  close(to[0]);close(from[1]);
  char plus[4096];int n=snprintf(plus,sizeof plus,"+fixture=%s",argv[4]);
  if(n<0||(size_t)n>=sizeof plus)_exit(3);
  char faultarg[32];snprintf(faultarg,sizeof faultarg,"+fault=%ld",fault);
  execl(argv[1],argv[1],"-M",argv[2],argv[3],plus,faultarg,(char *)NULL);_exit(3);
 }
 close(to[0]);close(from[1]);
 struct stream s={.tx=fdopen(to[1],"w"),.rx=fdopen(from[0],"r")};
 if(!s.tx||!s.rx){kill(pid,SIGTERM);return 2;}
 atlas_atc1_io io={&s,observe,submit,read_reply,ack,heartbeat,revoke};atlas_atc1_receipt receipt;
 enum atlas_atc1_result rc=atlas_atc1_load(&io,16,image,2u*ATLAS_ATC1_WORDS,pin,true,&receipt);
 free(image);
 int ok=0;char text[512]={0},extra;unsigned submits,acks,snapshots,cycles,retires;
 if(fault==0&&rc==ATC1_OK&&receipt.lease_id==16&&receipt.words==ATLAS_ATC1_WORDS&&receipt.running&&
    receipt.epoch==1&&receipt.sequence==65539&&!memcmp(receipt.digest,pin,32)&&
    fputs("Q\n",s.tx)!=EOF&&!line(&s,text)&&sscanf(text,"Q %u %u %u %u %u %c",&submits,&acks,&snapshots,&cycles,&retires,&extra)==5&&
    submits==65540&&acks==submits&&snapshots==524322&&cycles>0&&retires>=10){
  printf("PASS C host -> real ATC1 -> original Hack CPU: %u commands, %u ACKs, %u observations, %u RTL clocks, %u retires\n",submits,acks,snapshots,cycles,retires);
  ok=1;
 }else if(fault>0&&rc==ATC1_REVOKE_REQUESTED&&!receipt.words&&!receipt.running&&s.revoke_ok&&!s.revoked_retires&&
    s.revoked_submits==(fault==3?65540u:33u)&&s.revoked_acks==(fault==3?65539u:33u)){
  printf("PASS actual Classic fault %ld: %u submits, %u ACKs, no retirements; terminal revoke fixture\n",fault,s.revoked_submits,s.revoked_acks);
  ok=1;
 }else fprintf(stderr,"ATC1 cosimulation failed, client status=%d, response=%s, submits=%u ACKs=%u obs=%u last flags=%08x phase=%u epoch=%u seq=%u\n",rc,text,s.submits_seen,s.acks_seen,s.observes_seen,s.last.flags,s.last.phase,s.last.epoch,s.last.sequence);
 fclose(s.tx);fclose(s.rx);
 if(!ok)kill(pid,SIGTERM);
 int status=0;waitpid(pid,&status,0);
 if(ok&&WIFEXITED(status)&&WEXITSTATUS(status)==0)return 0;
 return 1;
}
