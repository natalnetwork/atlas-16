/* Image-pinned full ATD profile probe / optional fixed guest ROM boot.
 * Not a diagnostic scanner; no generic address or DDR mapping.
 * Native invocation remains gated by actual externally reviewed full
 * fit, boot, reservation and read-only mailbox identity. */
#define _POSIX_C_SOURCE 200809L
#define _FILE_OFFSET_BITS 64
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#include <unistd.h>
#include <stdbool.h>
#include <stdlib.h>
#include <signal.h>
#include <dirent.h>
#include <poll.h>
#include <sys/file.h>
#include <sys/sysmacros.h>
#include "atlas_ddr_full_host.h"
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
#ifndef ATLAS_ENABLE_FULL_BOOT
#error interactive exchange requires fixed reviewed boot ROM
#endif
#include "atlas_full_mmio_policy.h"
#include "atlas_ddr_interactive.h"
#include "atlas_linux_mouse.h"
#endif

#ifndef ATLAS_EXPECTED_RBF_SHA256
#define ATLAS_EXPECTED_RBF_SHA256 ""
#endif

#if defined(__arm__) && !defined(__aarch64__)
#define ATLAS_REQUIRE_PINNED_BOOT
#include "atlas_hps_live_gate.h"

static bool live(const char *boot,const char *digest){
    return geteuid()==0&&!strcmp(digest,ATLAS_EXPECTED_RBF_SHA256)&&
        boot_profile()&&boot_id_matches(boot)&&expected_rbf_matches(digest)&&other_ddr_users_absent();
}
typedef struct { volatile uint32_t *base; bool interactive; } full_mmio;
static int read_full(void *ctx,unsigned a,uint32_t *value){
    full_mmio *m=ctx;
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
    if(!atlas_full_read_allowed(m->interactive,a))return -1;
#else
    if(a!=0&&a!=1&&a!=2&&a!=3&&a!=11&&a!=30&&a!=31)return -1;
#endif
    volatile const uint32_t *p=m->base;
    __asm__ volatile("dmb sy" ::: "memory");*value=p[a];__asm__ volatile("dmb sy" ::: "memory");
    return 0;
}
static void *open_mailbox(bool writable){
    int flags=O_SYNC|O_CLOEXEC|O_NOFOLLOW|(writable?O_RDWR:O_RDONLY);
    int fd=open("/dev/mem",flags);struct stat s;
    if(fd<0||fstat(fd,&s)||!S_ISCHR(s.st_mode)||major(s.st_rdev)!=1||minor(s.st_rdev)!=1){
        if(fd>=0)close(fd);
        return MAP_FAILED;
    }
    void *p=mmap(NULL,MAP_SIZE,PROT_READ|(writable?PROT_WRITE:0),MAP_SHARED,fd,MAILBOX_PHYS);
    close(fd);return p;
}

#ifdef ATLAS_ENABLE_FULL_BOOT
#ifndef ATLAS_ROM_HEADER
#error fixed reviewed guest ROM header required
#endif
#include ATLAS_ROM_HEADER
#define ROM_WORDS (sizeof(atlas_boot_rom)/sizeof(atlas_boot_rom[0]))
_Static_assert(ROM_WORDS>0&&ROM_WORDS<=32768,"ROM capacity");
static int write_full(void *ctx,unsigned a,uint32_t v){
    full_mmio *m=ctx;
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
    if(!atlas_full_write_allowed(m->interactive,ROM_WORDS,a,v))return -1;
#else
    if(!((a==0&&(v==0xa716dd11u||v==0xa716dd12u||v==0xa716dd13u||v==2||v==4||v==6))||
         (a==2&&v<ROM_WORDS)||(a==3&&(v<=65535u||v==0x30000000u))))return -1;
#endif
    volatile uint32_t *p=m->base;
    __asm__ volatile("dmb sy" ::: "memory");p[a]=v;__asm__ volatile("dsb sy" ::: "memory");
    return 0;
}
static volatile sig_atomic_t stopped=0;
static void handle_stop(int sig){(void)sig;stopped=1;}
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
typedef struct { const char *boot,*digest; } live_proof;
static bool proof_live(void *ctx){live_proof *p=ctx;return live(p->boot,p->digest);}
#endif
static int boot_guest(const char *boot,const char *digest,const char *snapshot,const char *mouse_path){
    if(!live(boot,digest)||!isatty(STDIN_FILENO)){
        fputs("FAIL: full boot proof/interactive session not established; no writable MMIO opened.\n",stderr);return 3;
    }
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
    if(snapshot){
        atlas_disk_image check=ATLAS_DISK_IMAGE_INIT;
        if(!mouse_path||(strcmp(mouse_path,"-")&&!atlas_linux_mouse_path(mouse_path))||
           atlas_image_open(&check,snapshot,false)!=ATLAS_IMAGE_OK){
            fputs("FAIL: snapshot or explicitly selected relative mouse path invalid; no writable MMIO opened.\n",stderr);return 3;
        }
        atlas_image_close(&check);
    }
#else
    (void)snapshot;(void)mouse_path;
#endif
    void *p=open_mailbox(true);
    if(p==MAP_FAILED){fputs("FAIL: dedicated full mailbox unavailable.\n",stderr);return 4;}
    full_mmio mapped={.base=p};atlas_sector_bus bus={&mapped,read_full,write_full};
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
    if(snapshot){
        uint32_t abi=0;
        if(atlas_ddr_full_probe(bus)!=ATLAS_DDR_OK||read_full(&mapped,30,&abi)||abi!=0x00010001u){
            munmap(p,MAP_SIZE);fputs("FAIL: ABI 1.1 or closed guard no longer confirmed; no writes.\n",stderr);return 5;
        }
    }
#endif
    atlas_ddr_full_session session=ATLAS_DDR_FULL_SESSION_INIT;
    struct sigaction action={0};action.sa_handler=handle_stop;sigemptyset(&action.sa_mask);
    sigaction(SIGINT,&action,NULL);sigaction(SIGTERM,&action,NULL);sigaction(SIGHUP,&action,NULL);
    atlas_ddr_window_proof proof={.byte_base=0x30000000u,.size_bytes=0x08000000u,
        .kernel_reserved=true,.no_map=true,.exclusive_owner=true,.bridge_ready=true,.firmware_clear=true,.verified_bitstream=true};
    atlas_ddr_diag_result arm=stopped?ATLAS_DDR_CANCELLED:atlas_ddr_full_arm(&session,bus,proof,100000);
    atlas_ddr_diag_result start=ATLAS_DDR_ARGUMENT;
    atlas_load_result load=ATLAS_LOAD_HOLD_UNCONFIRMED;
    if(arm==ATLAS_DDR_OK&&!stopped)start=atlas_ddr_full_start(&session,100000);
    if(start==ATLAS_DDR_OK&&!stopped)load=atlas_ddr_full_load(&session,atlas_boot_rom,ROM_WORDS,true);
    printf("arm_result=%d start_result=%d load_result=%d rom_words=%zu\n",arm,start,load,(size_t)ROM_WORDS);fflush(stdout);
    int exchange_rc=0;
    if(load==ATLAS_LOAD_OK&&!stopped){
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
        if(snapshot){
            live_proof context={boot,digest};
            mapped.interactive=true;
            exchange_rc=atlas_ddr_interactive_run(&session,snapshot,mouse_path,&stopped,proof_live,&context);
            mapped.interactive=false;
        }else
#endif
        {
        puts("Guest RUN acknowledged. Observe HDMI. No host keyboard or storage service in this initial boot tool.");
        puts("Press Enter to revoke (600-second maximum).");fflush(stdout);
        struct pollfd term={.fd=STDIN_FILENO,.events=POLLIN};(void)poll(&term,1,600000);
        }
    }
    atlas_ddr_diag_result revoke=ATLAS_DDR_OK;
    if(session.reservation_required){
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
        if(snapshot&&!live(boot,digest))revoke=ATLAS_DDR_REVOKE_UNCERTAIN;
        else
#endif
        revoke=atlas_ddr_full_revoke(&session,100000);
    }
    munmap(p,MAP_SIZE);
    printf("revoke_result=%d reservation_retained_by_boot_profile=yes\n",revoke);fflush(stdout);
    if(revoke!=ATLAS_DDR_OK||session.reservation_required){
        fputs("FAIL: revoke uncertain; KEEP memory reserved and do not reload the FPGA.\n",stderr);return 6;
    }
    return load==ATLAS_LOAD_OK&&!exchange_rc?0:5;
}
#endif
#endif

int main(int argc,char **argv){
    bool inspect=argc==4&&!strcmp(argv[1],"--inspect-full-mailbox");
#ifdef ATLAS_ENABLE_FULL_BOOT
    bool boot=argc==5&&!strcmp(argv[1],"--boot-confirmed-full")&&!strcmp(argv[4],"--start-guest");
#else
    bool boot=false;
#endif
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
    bool exchange=argc==7&&!strcmp(argv[1],"--boot-confirmed-full")&&!strcmp(argv[4],"--start-exchange");
#else
    bool exchange=false;
#endif
    if(!inspect&&!boot&&!exchange){
        fprintf(stderr,"usage: %s --inspect-full-mailbox BOOT-ID EXPECTED-RBF-SHA256\n",argv[0]);
#ifdef ATLAS_ENABLE_FULL_BOOT
        fprintf(stderr,"or: %s --boot-confirmed-full BOOT-ID EXPECTED-RBF-SHA256 --start-guest\n",argv[0]);
#endif
#ifdef ATLAS_ENABLE_FULL_EXCHANGE
        fprintf(stderr,"or: %s --boot-confirmed-full BOOT-ID EXPECTED-RBF-SHA256 --start-exchange SNAPSHOT.img /dev/input/eventN-or--\n",argv[0]);
#endif
        return 2;
    }
#if defined(__arm__) && !defined(__aarch64__)
    if(!live(argv[2],argv[3])){
        fputs("FAIL: full boot/window/bitstream or owner checks failed; no MMIO opened.\n",stderr);return 3;
    }
    int lock=open("/tmp/atlas16-ddr-scan.lock",O_CREAT|O_RDWR|O_CLOEXEC|O_NOFOLLOW,0600);
    if(lock<0||flock(lock,LOCK_EX|LOCK_NB)){if(lock>=0)close(lock);fputs("FAIL: diagnostic owner lock unavailable.\n",stderr);return 3;}
    void *p=open_mailbox(false);
    if(p==MAP_FAILED){close(lock);fputs("FAIL: read-only full mailbox unavailable.\n",stderr);return 4;}
    full_mmio mapped={.base=p};atlas_sector_bus bus={&mapped,read_full,NULL};
    atlas_ddr_diag_result r=atlas_ddr_full_probe(bus);
    if(exchange){
        uint32_t abi=0;
        if(read_full(&mapped,30,&abi)||abi!=0x00010001u)r=ATLAS_DDR_ABI_MISMATCH;
    }
    munmap(p,MAP_SIZE);
    printf("full_probe_result=%d\n",r);fflush(stdout);
    if(r!=ATLAS_DDR_OK){close(lock);fputs("FAIL: full ATD1 guard not stable/closed; no writes.\n",stderr);return 5;}
    puts("PASS: verified full ATD1 identity, closed and drained guard; no MMIO writes in probe.");
#ifdef ATLAS_ENABLE_FULL_BOOT
    if(boot||exchange){int rc=boot_guest(argv[2],argv[3],exchange?argv[5]:NULL,exchange?argv[6]:NULL);close(lock);return rc;}
#endif
    close(lock);return 0;
#else
    fputs("FAIL: this tool runs only on the Cyclone V ARM HPS; no MMIO opened.\n",stderr);return 3;
#endif
}
