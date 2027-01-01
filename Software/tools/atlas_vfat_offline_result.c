#include "atlas_vfat_offline_result.h"
#include <string.h>
static int literal(const char **p,const char *end,const char *s){
    size_t n=strlen(s);if((size_t)(end-*p)<n||memcmp(*p,s,n))return 0;
    *p+=n;return 1;
}
static int decimal(const char **p,const char *end,uint32_t *out){
    if(*p==end||**p<'0'||**p>'9')return 0;
    uint32_t v=0;
    if(**p=='0'&&end-*p>1&&(*p)[1]>='0'&&(*p)[1]<='9')return 0;
    while(*p<end&&**p>='0'&&**p<='9'){
        unsigned d=(unsigned)(**p-'0');if(v>(UINT32_MAX-d)/10)return 0;
        v=v*10+d;(*p)++;
    }
    *out=v;return 1;
}
int atlas_vfat_offline_result(const char *b,size_t n,int status,uint32_t clusters,
    uint32_t *files,uint32_t *used){
    if(files)*files=0;
    if(used)*used=0;
    if(!b||!n||n>256||status||clusters<65525||!files||!used||files==used)return 0;
    const char *p=b,*end=b+n;uint32_t f,u,c;
    if(!literal(&p,end,"fsck.fat 4.2 (2021-01-31)\n/proc/self/fd/3: ")||
       !decimal(&p,end,&f)||!literal(&p,end," files, ")||
       !decimal(&p,end,&u)||!literal(&p,end,"/")||!decimal(&p,end,&c)||
       !literal(&p,end," clusters\n")||p!=end||c!=clusters||u>c)
        return 0;
    *files=f;*used=u;return 1;
}
