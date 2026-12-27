/* Shared exact live HPS gate for dedicated diagnostic/full profiles.
 * Included only by native ARM builds; never maps a device itself.
 * Define ATLAS_REQUIRE_PINNED_BOOT for image/boot-id/owner checks. */
#ifndef ATLAS_HPS_LIVE_GATE_H
#define ATLAS_HPS_LIVE_GATE_H
#define DT "/sys/firmware/devicetree/base"
#define PROFILE "diagnostic-ddr-v1"
#define MAILBOX_PHYS ((off_t)UINT64_C(0xff209000))
#define MAP_SIZE 4096u

static bool exact_file(const char *name,const void *want,size_t n){
    unsigned char b[256];if(n>=sizeof(b))return false;
    int fd=open(name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0)return false;
    size_t got=0;ssize_t k=0;
    while(got<sizeof(b)&&(k=read(fd,b+got,sizeof(b)-got))>0)got+=(size_t)k;
    bool ok=k==0&&got==n&&memcmp(b,want,n)==0;close(fd);return ok;
}
static bool memory_cmdline(void){
    FILE *f=fopen("/proc/cmdline","r");if(!f)return false;
    char b[4096];bool ok=fgets(b,sizeof(b),f)!=NULL;fclose(f);if(!ok)return false;
    unsigned mem=0,map=0;
    for(char *p=strtok(b," \t\r\n");p;p=strtok(NULL," \t\r\n")){
        if(!strncmp(p,"mem=",4)){if(strcmp(p,"mem=511M"))return false;mem++;}
        else if(!strncmp(p,"memmap=",7)){if(strcmp(p,"memmap=513M$511M"))return false;map++;}
    }
    return mem==1&&map==1;
}
static bool lower_system_ram(void){
    FILE *f=fopen("/proc/iomem","r");if(!f)return false;
    char b[512],name[128];unsigned long long lo,hi;unsigned ram=0;bool ok=true;
    while(fgets(b,sizeof(b),f)){
        if(sscanf(b," %llx-%llx : %127[^\n]",&lo,&hi,name)==3&&!strcmp(name,"System RAM")){
            if(lo!=0||hi!=UINT64_C(0x1fefffff)){ok=false;break;}ram++;
        }
    }
    fclose(f);return ok&&ram==1;
}
static bool boot_profile(void){
    struct utsname u;
    static const unsigned char reg[]={0x30,0,0,0,0x08,0,0,0};
    static const unsigned char phandle[]={0,0,1,0};
    static const char model[]="Terasic DE10-nano";
    return uname(&u)==0&&!strncmp(u.machine,"armv7",5)
        &&!strcmp(u.release,"5.15.1-MiSTer")
        &&exact_file("/etc/atlas16-boot-profile",PROFILE "\n",sizeof(PROFILE))
        &&exact_file(DT "/chosen/atlas16,boot-profile",PROFILE,sizeof(PROFILE))
        &&exact_file(DT "/model",model,sizeof(model))
        &&exact_file(DT "/reserved-memory/atlas16@30000000/reg",reg,sizeof(reg))
        &&exact_file(DT "/reserved-memory/atlas16@30000000/no-map","",0)
        &&exact_file(DT "/reserved-memory/atlas16@30000000/phandle",phandle,sizeof(phandle))
        &&exact_file(DT "/atlas16-ddr-owner/memory-region",phandle,sizeof(phandle))
        &&exact_file(DT "/atlas16-ddr-owner/compatible","natalnetwork,atlas16-ddr-owner\0",sizeof("natalnetwork,atlas16-ddr-owner"))
        &&exact_file(DT "/MiSTer_fb/status","disabled\0",sizeof("disabled"))
        &&exact_file(DT "/soc/spi@fff00000/spiusb@0/status","disabled\0",sizeof("disabled"))
        &&memory_cmdline()&&lower_system_ram()
        &&exact_file("/sys/class/fpga_bridge/br0/state","enabled\n",8)
        &&exact_file("/sys/class/fpga_bridge/br1/state","enabled\n",8)
        &&exact_file("/sys/class/fpga_bridge/br2/state","enabled\n",8)
        &&exact_file("/sys/class/fpga_manager/fpga0/state","operating\n",10);
}
#if defined(ATLAS_ENABLE_DIAG_WRITE) || defined(ATLAS_REQUIRE_PINNED_BOOT)
static bool hexlower(char c){return (c>='0'&&c<='9')||(c>='a'&&c<='f');}
static bool boot_id_matches(const char *id){
    if(strlen(id)!=36)return false;
    for(unsigned i=0;i<36;i++){
        bool dash=i==8||i==13||i==18||i==23;
        if(dash?id[i]!='-':!hexlower(id[i]))return false;
    }
    char n[38];memcpy(n,id,36);n[36]='\n';n[37]=0;
    return exact_file("/proc/sys/kernel/random/boot_id",n,37);
}
static bool expected_rbf_matches(const char *expected){
    if(strlen(expected)!=64)return false;
    for(unsigned i=0;i<64;i++)if(!hexlower(expected[i]))return false;
    /* Fixed local read-only command: no input from arguments in command text. */
    FILE *f=popen("/usr/bin/sha256sum /media/fat/menu.rbf 2>/dev/null || /bin/busybox sha256sum /media/fat/menu.rbf 2>/dev/null","r");
    if(!f)return false;
    char b[256];bool ok=fgets(b,sizeof(b),f)!=NULL;
    int rc=pclose(f);
    return ok&&rc==0&&!strncmp(b,expected,64)&&b[64]==' ';
}
static bool other_ddr_users_absent(void){
    DIR *d=opendir("/proc");if(!d)return false;
    bool ok=true;unsigned seen=0;struct dirent *e;
    while((e=readdir(d))!=NULL){
        char *end;long pid=strtol(e->d_name,&end,10);
        if(!*e->d_name||*end||pid<=0||pid==(long)getpid())continue;
        char path[128],line[1024];
        snprintf(path,sizeof(path),"/proc/%ld/comm",pid);
        FILE *f=fopen(path,"r");
        if(!f){if(errno==ENOENT||errno==ESRCH)continue;ok=false;break;}
        bool got=fgets(line,sizeof(line),f)!=NULL;fclose(f);
        if(!got)continue;
        seen++;if(!strcmp(line,"MiSTer\n")){ok=false;break;}
        snprintf(path,sizeof(path),"/proc/%ld/maps",pid);
        f=fopen(path,"r");
        if(!f){if(errno==ENOENT||errno==ESRCH)continue;ok=false;break;}
        while(fgets(line,sizeof(line),f))if(strstr(line,"/dev/mem")||strstr(line,"/dev/uio")){ok=false;break;}
        fclose(f);if(!ok)break;
    }
    closedir(d);return ok&&seen>0;
}
#endif
#endif
